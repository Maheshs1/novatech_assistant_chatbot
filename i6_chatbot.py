from dotenv import load_dotenv
from google import genai
from google.genai import types, errors
from config import SYSTEM_PROMPT, MODEL, MAX_HISTORY_MESSAGES
import random
import time
import re

load_dotenv()

ORDER_ID_PATTERN = re.compile(r"(?:order|id)\D{0,20}?(\d{3,10})", re.IGNORECASE)
SENTENCE_END = re.compile(r"[.!?।](\s|$)")
UNSAFE = re.compile(r"refund.{0,40}(approved|credited|processed)|refund ho gaya", re.IGNORECASE)
SAFE_REPLY = "I can't confirm refunds here. A human agent will follow up on your request."

def extract_order_id(text: str) -> str | None:
  match = ORDER_ID_PATTERN.search(text)
  return match.group(1) if match else None

def build_system_prompt(facts: dict) -> str:  
  if not facts["order_id"]:
    return SYSTEM_PROMPT
  return f"{SYSTEM_PROMPT}\n\n known facts (always use these, never ask again): \n"f"- Customer's order ID: {facts['order_id']}"

client = genai.Client()

def ask(question: list[dict], max_retries: int, facts: dict, max_wait=5) -> tuple[str, object]:  
  time_passed = 0
  for attempt in range(max_retries+1):
    try: 
      responses = client.models.generate_content_stream(
          model=MODEL["name"],
          contents=question,
          config=types.GenerateContentConfig(
          temperature=0.4,          
          max_output_tokens=60,
          system_instruction=build_system_prompt(facts=facts)
        )
      ) 
      full_reply,buffer, info, blocked = "", "", None, False
      for chunk in responses:    
        info = chunk
        if blocked or not chunk.text:
          continue
        buffer+=chunk.text
        while(m := SENTENCE_END.search(buffer)):
          sentence, buffer = buffer[:m.end()], buffer[m.end():]
          if UNSAFE.search(sentence):
            blocked = True
            break
          print(sentence, end="", flush=True)
          full_reply+=sentence
          
      cut_off = info is not None and info.candidates[0].finish_reason == 'MAX_TOKENS'
      if not blocked and buffer and not cut_off:
        if UNSAFE.search(buffer):
          blocked= True
        else:
          print(buffer, end="", flush=True)
        full_reply+=buffer

      if blocked:
        print(SAFE_REPLY, end="", flush=True)
        full_reply = SAFE_REPLY
      return full_reply, info
    except errors.APIError as e: 
      if e.code == 429:
        if attempt == max_retries:
          raise
        delay = 2**attempt
        time_passed+=delay
        if time_passed > 5:
          print(f"We are experiencing high number of request... please try later OWN")
          raise
        
        jitter = random.uniform(0,1)
        sleep_time = delay+jitter
        print(f"Hit {e.code} error. Retrying in {sleep_time:.2f} (attempt: {attempt})")
        time.sleep(sleep_time)
      else: 
        raise
 

def chat_turn(history: list[dict], user_msg: str, facts: dict) -> dict:
  new_chat = history.copy()
  user_chat = {"role":"user", "parts": [{"text": user_msg}]}
  new_chat.append(user_chat)
  full_reply, info = ask(new_chat, 3, facts=facts)
  
  print()
  # print(info.candidates[0].finish_reason)  
  if info.candidates[0].finish_reason == 'MAX_TOKENS':
    print("⚠️ reply was cut off")
  
  history.append(user_chat)
  history.append({"role":"model", "parts": [{"text": full_reply}]})  

  usage = info.usage_metadata

  input_cost = usage.prompt_token_count*MODEL["in"]/1_000_000
  output_cost = usage.candidates_token_count*MODEL["out"]/1_000_000

  thinking_cost = (usage.thoughts_token_count or 0)*MODEL["out"]/1_000_000
  return {"text": full_reply, "input": input_cost, "output": output_cost, "thinking": thinking_cost, "cost": input_cost+thinking_cost+output_cost}

def main():
  histories = []
  tokens = []
  tokens_len = 0
  session_cost = {"input":0, "thinking":0, "output":0, "total":0}
  total_cost = 0
  facts = {"order_id": None}
  
  while True:
    try:
      query = input("User: ").strip()  
      if not query:
        continue
      if query.lower() in ["exit", "quit"]:
        break  
      elif query == '/reset':
        tokens = []
        tokens_len = 0        
        histories = []
        facts = {"order_id": None}
        continue
      elif query == '/cost':
        if total_cost!=0:
          print(f"in: ${session_cost["input"]:<12.8f} | thinking: ${session_cost["thinking"]:<12.8f} out: ${session_cost["output"]:<12.8f} | cost: ${session_cost["total"]:<12.8f}")
        else:
          print("Please start the chat to get the cost")
        continue
      
      tokens.append(query)
      tokens_len+=len(query)/2.5      
      if facts["order_id"] is None:
        facts["order_id"] = extract_order_id(query)

      while tokens_len>500 and len(tokens)>4:
        user_chat_token = tokens.pop(0)
        bot_chat_token = tokens.pop(0)
        tokens_len-=(len(user_chat_token)/ 2.5)
        tokens_len-=(len(bot_chat_token)/2.5)
        rem1 = histories.pop(0)
        rem2 = histories.pop(0)        
      usage_data = chat_turn(history=histories, user_msg=query, facts=facts)
      total_cost+=usage_data["cost"]
      session_cost["input"]+=usage_data["input"]
      session_cost["thinking"]+=usage_data["thinking"]
      session_cost["output"]+=usage_data["output"]
      session_cost["total"]+=usage_data["cost"]

      tokens.append(usage_data["text"])
      tokens_len+=len(usage_data["text"])/2.5
      print(f"in: ${usage_data["input"]:<12.8f} | thinking: ${usage_data["thinking"]:<12.8f} out: ${usage_data["output"]:<12.8f} | total: ${usage_data["cost"]:<12.8f} | total_cost: {total_cost:.8f}")
    except KeyboardInterrupt:
      print("Byee 👋... good to see you")
      break
    except Exception as e:
      print(f"Error processing the request: Try again. {e}")

if __name__ == '__main__':  
  main()       