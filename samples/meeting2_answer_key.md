# Meeting 2: Saffron app, release 2.4 check-in (answer key)

A synthetic 4-minute meeting for testing. Use it to check what the app extracts.

Files:
- `meeting2_teams.vtt`: Teams export with real names.
- `meeting2_unnamed_speakers.json`: the same meeting with generic labels (Speaker A to D), to test speaker naming.

## Who is who

| Label | Person | Can Claude tell from the talk? |
|---|---|---|
| Speaker A | Arjun Mehra (lead) | No. Nobody says his name. Should stay unknown. |
| Speaker B | Kavya Iyer (design) | Yes. Arjun says "Kavya, the new restaurant menu screens". |
| Speaker C | Daniel Brooks (backend) | Yes. Arjun says "Daniel, the order API...". |
| Speaker D | Sana Qureshi (QA) | No. Nobody says her name. Should stay unknown. |

## Expected tickets (8)

| # | Ticket | Assignee | Due | Priority |
|---|---|---|---|---|
| 1 | Rewrite the order API rate limiter to count per user, and load test it against last Friday's traffic | Daniel | Wednesday | High ("top priority") |
| 2 | Run the full checkout regression on staging once the limiter is ready | Sana | after Wednesday | not stated |
| 3 | Share updated menu designs with dietary filters moved to the top as icons | Kavya | Thursday | not stated |
| 4 | Add screen reader labels for the filter icons to the design spec | Kavya | not stated | not stated |
| 5 | Compile affected users and phone models for the duplicate push notification | Sana (not Kavya, who declined) | Tuesday | not stated |
| 6 | Fix the duplicate "order is on the way" notification after release | none (no owner yet) | after release | not stated |
| 7 | Update release notes and send them to the support team | Arjun | before launch | not stated |
| 8 | Export new app store screenshots with the new menu | Kavya | after Thursday | not stated |

## Traps (things that should NOT become tickets, or are easy to get wrong)

- Dark mode: explicitly not in this release, "maybe revisit next quarter". Not a ticket.
- Release date stays the 18th: a decision, not a task.
- Ticket 5 was first offered to Kavya, who said she was swamped. Sana took it. The assignee must be Sana.
- Ticket 6 has no owner. The assignee should be empty, not guessed.
- Small talk (camera, coffee, water) should be ignored.
- In the unnamed version, tickets 2, 5 and 7 belong to speakers Claude can't name. Check they come out unassigned or with the label, and that you can fix the names in step 1 and re-extract.
