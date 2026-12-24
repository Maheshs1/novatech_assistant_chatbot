It's a NovaTech Assistant Chatbot helps you to answer the user's query eliminating the middle man to handle the most of the queries. Currently it takes the orderId from users and hand it over to the human support agent to take care of the rest of the activities.

Working Demo
'''
User: Heyy theree... where's my order with id 435
Hello! Thank you for reaching out to NovaTech support. I would be more than happy to help you with your order today.

I have noted your order ID (435). A human support agent will follow up with you shortly to assist you further.

Please remember not to share any sensitive information like passwords or financial details with anyone.

Have a wonderful day!
in: $0.00003810 | thinking: $0.00000000 out: $0.00019750 | total: $0.00023560 | total_cost: 0.00023560
User: Whats my id again?
Hello! Your order ID is 435.

A human support agent will follow up with you shortly regarding your order. Please let me know if you have any other questions related to your NovaTech support request!
in: $0.00006390 | thinking: $0.00000000 out: $0.00011250 | total: $0.00017640 | total_cost: 0.00041200
User: /reset
User: Whats my id again?
Hello! Welcome to NovaTech support. I would be happy to help you with your order.

Could you please provide your order ID? Once you share it, a human agent will follow up to assist you.

_(Please note: For your safety and security, please do not share any sensitive personal credentials or passwords with me.)_
in: $0.00003480 | thinking: $0.00000000 out: $0.00017500 | total: $0.00020980 | total_cost: 0.00062180
User: /cost
in: $0.00013680 | thinking: $0.00000000 out: $0.00048500 | cost: $0.00062180  
User: Byee 👋... good to see you
'''

Features:

1. Streaming output
2. Sliding-window memory
3. per-turn and session cost tracking
4. 429-retry with backoff+jitter, guardrails (no credentials, human handoff)

Setup:
Python 3.12+, venv, pip install -r requirements.txt, .env

Design decisions:

1. Using gemini-3.5-flash-lite to make sure it can handle the large number of messages cost effectively while maintaining the response quality
2. T=0.4 to ensure the response is almost determinstic yet it feels not like a robot and very human response
3. A 10 message window to make sure that we don't fill our chatbot with unnecessary messages.

Known Limitiations and next steps:

1. Handles only the order id and no extra lookup

