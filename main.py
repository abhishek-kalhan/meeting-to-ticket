from dotenv import load_dotenv

load_dotenv()

from anthropic import Anthropic
client = Anthropic()
model = "claude-haiku-5-5"

message = client.messages.create(
    model = model,
    max_tokens = 1000,
    system="You are a helpful assistant. Keep answers short and simple",
    messages = [
        {
            "role" : "user",
            "content": "What is Quantum Computing, answer in one sentence"
        }
    ]
)
print(message.content[0].text)