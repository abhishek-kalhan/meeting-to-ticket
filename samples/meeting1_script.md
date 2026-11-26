# Meeting script: ShopEase weekly sync (synthetic test data)

Speakers: Priya (product manager), Rahul (backend developer), Neha (customer success)

**PRIYA:** Okay, let's start. Morning, everyone. Before we begin, did anyone watch the match last night?

**RAHUL:** I did. Terrible ending. Let's not talk about it.

**NEHA:** *(laughs)* Agreed. Moving on.

**PRIYA:** Alright. First item: the checkout bug. Rahul, where are we?

**RAHUL:** So the payment page crashes when someone applies two discount codes together. I found the cause. It's in the coupon validation function. I can fix it, but I need a day for testing.

**PRIYA:** Can you have it done by Friday?

**RAHUL:** Yes, Friday works. I'll fix the double-coupon crash and add tests for it.

**PRIYA:** Great. That's a high priority, since customers are hitting it every day.

**NEHA:** Thank you. I've had about fifteen complaints this week alone.

**PRIYA:** Next item. Neha, the onboarding emails.

**NEHA:** Right. New users say the welcome email is confusing. It has too many links. I'd like to rewrite it with just one clear button.

**PRIYA:** Makes sense. Can you draft the new version?

**NEHA:** Sure. I'll send the draft to you by next Wednesday.

**PRIYA:** Perfect. Medium priority.

**RAHUL:** Small thing on that. When the new email is ready, I'll need to update the template in the system. Just let me know.

**NEHA:** Will do.

**PRIYA:** Okay. Third item: the client report for GreenLeaf Foods. They want monthly order numbers.

**RAHUL:** I can pull the data from the database.

**PRIYA:** Good. Rahul, please pull last month's order data for GreenLeaf. Neha, can you turn it into a short report and send it to the client?

**NEHA:** Yes. When do they need it?

**PRIYA:** End of next week, so the 6th.

**NEHA:** Got it. Rahul, if you can get me the data by Tuesday, I'll have the report out by the 6th.

**RAHUL:** Tuesday is fine.

**PRIYA:** Last thing. I've been thinking we should maybe add dark mode to the app at some point. No decision yet, just an idea. Let's discuss it next month.

**NEHA:** Customers would like that.

**RAHUL:** Sounds fun, but not this sprint, please.

**PRIYA:** *(laughs)* Agreed, not this sprint. Oh, and one more: someone needs to update the FAQ page with the new return policy.

**NEHA:** I can take that.

**PRIYA:** Thanks, Neha. No rush on that one.

**PRIYA:** Okay, I think that's everything. Quick recap: Rahul fixes the coupon bug by Friday, Neha drafts the email by Wednesday, Rahul sends GreenLeaf data by Tuesday, Neha sends the report by the 6th, and Neha updates the FAQ. Thanks, everyone.

**RAHUL:** Thanks. Bye.

**NEHA:** Bye!

## Answer key: tickets the app should find

| # | Title | Assignee | Due | Priority |
|---|---|---|---|---|
| 1 | Fix crash when two discount codes are applied + add tests | Rahul | Friday | High |
| 2 | Draft new welcome email with one clear button | Neha | Next Wednesday | Medium |
| 3 | Pull last month's order data for GreenLeaf Foods | Rahul | Tuesday | Not stated |
| 4 | Create and send monthly report to GreenLeaf Foods | Neha | The 6th | Not stated |
| 5 | Update FAQ page with new return policy | Neha | None ("no rush") | Low |

Should NOT become tickets:
- The match small talk
- Dark mode (only an idea, "no decision yet")
- Rahul updating the email template (depends on Neha's draft, no clear timing; skip or mark as follow-up)
