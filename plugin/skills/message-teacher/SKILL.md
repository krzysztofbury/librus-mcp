---
name: message-teacher
description: Write and send a Librus message to a teacher, the class tutor or the school office, with the user approving the exact text before it goes. Use when the user asks to message, write to or reply to someone at school through Librus.
---

# Message a teacher

A sent message lands in the school's records under the user's login and cannot
be withdrawn. The user approves every message; you send only on their explicit
yes to the exact text.

## Before you start

Sending is off unless the server's operator turned it on. When
`preview_message` is missing from the tools, tell the user that sending is
disabled (the `send_message` feature in the server's configuration) and stop.

## Steps

1. **Login.** Call `list_accounts`. With more than one alias, ask which child's
   login the message is from.
2. **Recipient.** Call `get_recipient_types`, then `get_recipients` with the
   group's reference (on legacy accounts a hierarchical group first needs
   `get_recipient_choices`). `get_teacher_subjects` maps a subject to a
   teacher's name, but only `get_recipients` references can address a message.
   For a reply, take the correspondent's name from `get_messages` and find them
   the same way. Done when the user confirmed exactly one person per recipient.
3. **Draft.** Write the subject and body in the language and tone the user
   asks for. For a Polish school a formal greeting and a sign-off with the
   parent's name is usual. Show the draft and revise it until the user approves
   the text.
4. **Preview.** Call `preview_message` with exactly the approved message. Show
   the recipients, subject and body from the result and ask for a plain yes.
   The preview expires after five minutes; after that, preview again.
5. **Send.** After the yes, call `send_message` with the same message, the
   `confirmation_token` and `confirm` true. When the client shows a
   confirmation form, the user's answer there decides.
6. **Result.** A sent message: tell the user. When `data.status` is unknown or
   `durable.requires_reconciliation` is true, the message may or may not have
   gone: call `get_send_outcome` with the token, tell the user what it says,
   and ask them to check the sent folder in Librus. Each preview is sent at
   most once; a new attempt starts again at step 4 with the user's yes.
