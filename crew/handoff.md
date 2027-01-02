# Handing jobs to bots

The main chat is for the director and the author. Bots do the long jobs in their own short memory, so the
author never needs a new chat for each reel.

## Why

Claude re-reads the whole chat on every step. In a chat of about 275,000 tokens, each step cost about 5 cents
before any work was done. A bot started at about 6,000 tokens, so its steps cost well under a cent each.
But starting a bot and reading its answer also costs something.

Tested on 2 January 2027, the same job both ways (list-price estimates, one run each):

| Job | In the long chat | Handed to a bot |
| --- | --- | --- |
| Judge a script: 2 steps in the chat | $0.17 | $0.40 |
| Check 12 stills of a video: 4 steps in the chat | $0.36 | $0.51 |

So a bot is **not** cheaper for a short job. But the bot checked the stills in 16 small steps, where the chat did it in 4.
Re-reading during those 16 steps cost the bot about 21 cents. In the long chat, 16 steps would cost about 83 cents in re-reading alone.
By these sums a bot pays off from roughly five steps, and saves more with each step after that. Long jobs are
worked out here, not measured yet. The next full reel will show it.

## Who does what

| Job | Where | Why |
| --- | --- | --- |
| Facts and key ideas | Bot: content-researcher | Long pages, many steps |
| Openings and script | Bot: scripting-bot, all drafts in one run | Many drafts |
| Judging the script | Bot: audience-critic | Costs a little more, but it must not know the plans |
| Voice | Bot: reels-editor | Many recordings and fixes |
| The video | Bot: reels-editor | The longest job, so the biggest saving |
| Final checks | Bot: media-editor, not the one that made it | Fresh eyes |
| Caption, title, small fixes | Main chat | One or two steps |
| Anything the author must approve | Main chat | Only the author can say yes |

## Rules for the director

1. Hand over one whole job, not a small piece. Join small roles into one bot run.
2. Give the bot its sheet, the exact files to read, the folder to write in, and what "done" means. Don't paste files into the message.
3. Ask for an answer of at most 80 words: what was made, what is wrong, what it needs. The work itself stays in files.
4. Don't open the bot's files in the main chat unless the author asks or something is wrong.
5. For a fix, send it to the same bot again. It still remembers the job.
6. After each step, update `reels/<reel>/status.md` in under 15 lines: what is done, what the author said, what is next. Then the chat can be
   shortened at any time and nothing is lost.
7. In the main chat, do several small things in one step instead of one at a time.

Keep each sheet's `tools:` line short. Every extra tool makes the bot start bigger.
