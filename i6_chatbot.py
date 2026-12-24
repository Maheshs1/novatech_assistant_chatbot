from dotenv import load_dotenv
from google import genai
from google.genai import types, errors
from config import SYSTEM_PROMPT, MODEL, MAX_HISTORY_MESSAGES
import random
import time

load_dotenv()

client = genai.Client()

def ask(question: list[dict], max_retries: int) -> tuple[str, object]:
  for attempt in range(max_retries+1):
    try: 
      responses = client.models.generate_content_stream(
          model=MODEL["name"],
          contents=question,
          config=types.GenerateContentConfig(
          temperature=0.4,
          max_output_tokens=400,
          system_instruction=SYSTEM_PROMPT
        )
      ) 
      full_reply = ""
      info = ""
      for chunk in responses:    
        if chunk.text:
          full_reply +=chunk.text
          print(chunk.text, end="", flush=True)
        info = chunk  
      return full_reply, info
    except errors.APIError as e: 
      if e.code == 429:
        if attempt == max_retries:
          raise

        delay = 2**attempt
        jitter = random.uniform(0,1)
        sleep_time = delay+jitter
        print(f"Hit {e.code} error. Retrying in {sleep_time:.2f} (attempt: {attempt})")
        time.sleep(sleep_time)
      else: 
        raise
 

def chat_turn(history: list[dict], user_msg: str) -> dict:
  new_chat = history.copy()
  user_chat = {"role":"user", "parts": [{"text": user_msg}]}
  new_chat.append(user_chat)
  full_reply, info = ask(new_chat, 3)
  
  print()
  if info.candidates[0].finish_reason == 'MAX_TOKENS':
    print("⚠️ reply was cut off")
  
  history.append(user_chat)
  history.append({"role":"model", "parts": [{"text": full_reply}]})
  while len(history) > MAX_HISTORY_MESSAGES:
    history.pop(0)

  usage = info.usage_metadata

  input_cost = usage.prompt_token_count*MODEL["in"]/1_000_000
  output_cost = usage.candidates_token_count*MODEL["out"]/1_000_000

  thinking_cost = (usage.thoughts_token_count or 0)*MODEL["out"]/1_000_000
  return {"text": full_reply, "input": input_cost, "output": output_cost, "thinking": thinking_cost, "cost": input_cost+thinking_cost+output_cost}

def main():
  histories = []
  session_cost = {"input":0, "thinking":0, "output":0, "total":0}
  total_cost = 0
  
  while True:
    try:
      query = input("User: ").strip()  
      if not query:
        continue
      if query.lower() in ["exit", "quit"]:
        break  
      elif query == '/reset':
        histories = []
        continue
      elif query == '/cost':
        if total_cost!=0:
          print(f"in: ${session_cost["input"]:<12.8f} | thinking: ${session_cost["thinking"]:<12.8f} out: ${session_cost["output"]:<12.8f} | cost: ${session_cost["total"]:<12.8f}")
        else:
          print("Please start the chat to get the cost")
        continue

      usage_data = chat_turn(history=histories, user_msg=query)
      total_cost+=usage_data["cost"]
      session_cost["input"]+=usage_data["input"]
      session_cost["thinking"]+=usage_data["thinking"]
      session_cost["output"]+=usage_data["output"]
      session_cost["total"]+=usage_data["cost"]

      print(f"in: ${usage_data["input"]:<12.8f} | thinking: ${usage_data["thinking"]:<12.8f} out: ${usage_data["output"]:<12.8f} | total: ${usage_data["cost"]:<12.8f} | total_cost: {total_cost:.8f}")
    except KeyboardInterrupt:
      print("Byee 👋... good to see you")
      break
    except Exception as e:
      print(f"Error processing the request: Try again. {e}")

if __name__ == '__main__':  
  main()  
    
 
  # question_history = histories.copy()
  # question_history.append({"role":"user","parts": [{"text": query}]})
  # print(question_history)
  # stream = ask(question=question_history)
  # full_reply = ""
  # last_info = ""
  # print("bot: ", end="")
  # for chunk in stream:
  #   if chunk.text:
  #     print(chunk.text, end="", flush=True)
  #     full_reply += chunk.text
  #   last_info = chunk
  # if last_info.candidates[0].finish_reason != 'STOP':
  #   continue

  # print()
  # histories.append({"role":"user","parts": [{"text": query}]})
  # histories.append({"role":"model", "parts": [{"text": full_reply}]})  
  # if last_info == "":
  #   continue

  # cost = last_info.usage_metadata.prompt_token_count*MODEL["in"]/1_000_000 + last_info.usage_metadata.candidates_token_count*MODEL["out"]/1_000_000
  # total_cost+=cost
  # print(f"{last_info.usage_metadata.total_token_count} ${cost:.9f} ${total_cost:.9f}")  
  


