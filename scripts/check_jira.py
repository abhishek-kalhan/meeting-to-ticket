import os, requests
from dotenv import load_dotenv
load_dotenv()

r = requests.get(
    f'{os.getenv("JIRA_BASE_URL")}/rest/api/3/myself',
    auth=(os.getenv("JIRA_EMAIL"), os.getenv("JIRA_API_TOKEN")),
)
print(r.status_code, r.json().get("displayName"))