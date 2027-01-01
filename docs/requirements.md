# Requirements

## The problem

A group chat can't decide where to go. Someone suggests a place, two people react, one person quietly hates it, and the plan dies or the loudest person wins.

## Who it's for

- **The host** starts the plan and wants an answer without chasing people.
- **Guests** open a link from a chat on their phone. They won't make an account.
- **The quiet one** doesn't want to be the person who says no.

## What it must do

| # | Requirement | Where it's met |
|---|---|---|
| 1 | Joining takes one link and no account | Random link and browser token |
| 2 | Nobody gets outvoted into a place they'd hate | 60% of the score is the unhappiest person |
| 3 | No place someone can't get into or afford | Age and budget are hard limits |
| 4 | Budgets, ages and answers stay private | The API only returns names, votes and predicted ratings |
| 5 | Works on a phone | Checked at 390 px wide |
| 6 | People can delete their data | "Delete everything about me" |
| 7 | The model is never worse than the simple formula | It must beat the formula on people it hasn't seen |

One limit to requirement 4: if a 19+ place is missing from a small group's list, friends could guess why.

## The process, before and after

| Before | After |
|---|---|
| Someone asks "what are we doing Friday?" | Host starts a plan and shares the link |
| People suggest places one at a time | Everyone answers the same questions once |
| The chat debates, and quiet people stay quiet | Places are ranked for the whole group |
| Someone gives up and picks | The group votes and the host picks |

## How we'll know it works

Time three real plans the old way and three with Senergy, from the first message to a decision.

| Measure | Group chat | Senergy |
|---|---|---|
| Minutes to a decision | not measured yet | not measured yet |
| People who gave an opinion | not measured yet | not measured yet |
| Average rating after going | not measured yet | not measured yet |

## Not doing

Bookings, chat, opening hours, and cities other than Waterloo and Kitchener.
