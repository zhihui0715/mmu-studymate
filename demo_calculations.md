# Demo calculations

Worked out before the presentation, so nobody has to calculate live. Run `python seed_demo.py` on the morning of the demo. The due dates count from that day, so these numbers stay the same.

## 1. The score of one task

**Score = priority × urgency × subject weight**

- Priority: Low 1, Medium 2, High 3, Critical 4
- Urgency: 1 ÷ (days left + 1). Late tasks: 1 + 0.1 for each day late (at most 2)
- Subject weight: set on the Subjects page. A task without a subject counts as 1

Exams, tests and projects also count 1.2 times in the last 3 teaching weeks and 1.5 times in the exam period. The demo accounts have no open task of these types.

## 2. Smart sort (`demo@studymate.test`, Upcoming)

| Task | Priority | Days left | Weight | Calculation | Score |
|---|---|---|---|---|---|
| Maths III tutorial | High | 2 | 1 | 3 × 1/3 × 1 | **1.00** |
| Mini IT progress update | Medium | 3 | 1.5 | 2 × 1/4 × 1.5 | **0.75** |
| Physics lab report | Critical | 6 | 1 | 4 × 1/7 × 1 | **0.57** |
| English reading quiz | Low | 1 | 1 | 1 × 1/2 × 1 | **0.50** |
| Physics tutorial | Medium | 3 | 1 | 2 × 1/4 × 1 | **0.50** |
| Club meeting notes (no subject) | Medium | 4 | 1 | 2 × 1/5 × 1 | **0.40** |

The first task is different for three of the sorts:

| Sort | First task | Why |
|---|---|---|
| Smart | Maths III tutorial | Highest score |
| Priority | Physics lab report | The only Critical task |
| Due date | English reading quiz | Due tomorrow |
| Subject | Maths III tutorial | CMT comes first from A to Z |

**What to say:** the lab report is Critical but due in 6 days. The quiz is due tomorrow but Low. Smart sort looks at both, so the Maths tutorial goes first. Mini IT and Physics tutorial have the same priority and due date, and only the subject weight (1.5) puts Mini IT higher.

## 3. Weekly workload

**This week** = the scores of all open tasks due in the next 7 days, late ones included. **Your usual** = the average of the past 4 weeks.

- High: more than 1.5 × your usual
- Low: less than 0.7 × your usual
- Moderate: in between

| Account | Past 4 weeks | Your usual | Low below | High above | This week | Level |
|---|---|---|---|---|---|---|
| `demo@` | 2.82, 3.73, 2.85, 3.77 | 3.29 | 2.30 | 4.94 | 6.82 | **High** |
| `steady@` | 3.48, 3.39, 3.81, 3.48 | 3.54 | 2.48 | 5.31 | 4.26 | **Moderate** |
| `relaxed@` | 6.13, 7.17, 7.67, 7.49 | 7.11 | 4.98 | 10.67 | 0.54 | **Low** |
| `new@` | no tasks | none | none | none | 1.57 | **Not enough history** |

## 4. From High to Low, live (`demo@studymate.test`)

Tick these tasks on the Dashboard, in this order. "Your usual" stays 3.29.

| Tick | Minus | Score left | Level |
|---|---|---|---|
| Start | | 6.82 | **High** |
| English reflection | 2.00 | 4.82 | **Moderate** |
| Physics worksheet 7 | 1.10 | 3.72 | Moderate |
| Maths III tutorial | 1.00 | 2.72 | Moderate |
| Mini IT progress update | 0.75 | 1.97 | **Low** |

Run `python seed_demo.py` again to go back to High.

**Short on time?** Log in to `demo@`, `steady@` and `relaxed@` in three browser windows before the presentation and show them one after another.
