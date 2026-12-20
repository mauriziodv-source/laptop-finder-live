# LOGINS: one app, its own logins, clear names

n8n (and most tools) keep every login in one flat list called **Credentials**. n8n does not know which app a login
belongs to. If two apps share a login, a change made for one app changes the other one too.

**It happened to us (16 Dec 2026):** a new app reused a support desk's Gmail login. To fix the new app, the login was
switched to another Google account with **Switch account**. The support desk then read the wrong inbox for ten minutes,
opened 10 wrong tickets and sent 10 automatic replies to real people. They cannot be recalled.

## The rules
1. **Create the app's logins first**, before you build any workflow step.
2. **One app = its own logins.** Never pick another app's login, even "just for a test".
3. **Name every login `APP · service · account`**, for example `MYDESK · Gmail · test-account` or `MYDESK · run token`.
   Typing the app name into the search box then shows only its logins. Put the app and its purpose in the description too.
4. **Never use Switch account on an existing login.** It changes every workflow that uses it. Create a new login instead.
   (Renewing the SAME Google account is fine.)
5. **To choose a login, use the step's dropdown** ("Credential to connect with"). That changes only that step.
6. **Green "Account connected" is not proof.** It can stay green after Google stops accepting the login. Only a real
   test email proves it.
7. **Send from a test Gmail account**, not your work or main mailbox, and only to yourself during the lab.
8. **Remove access after the course:** in your Google account > Security > Third-party access, remove n8n.

## If your workflow READS a mailbox: add the mailbox lock
A workflow that reads email, creates tickets or replies must check WHICH mailbox it is connected to, every run, before
it does anything. If the login was ever switched, it stops instead of reading someone's personal inbox.

Add two steps right after the email trigger:

**1. HTTP Request "Which mailbox is this?"**
- Method GET, URL `https://gmail.googleapis.com/gmail/v1/users/me/profile`
- Authentication: Predefined credential type > Gmail OAuth2 > **the same login as the trigger**
- Settings: Execute Once ON. On Error: Stop Workflow.

**2. Code "Approved mailbox only"** (JavaScript, Run Once for All Items):
```javascript
// Only these mailboxes may be read. Add one only with the owner's approval.
const APPROVED = ['support@your-domain.com'];
const connected = String($input.first()?.json?.emailAddress ?? '').trim().toLowerCase();
if (!APPROVED.includes(connected)) {
  throw new Error('BLOCKED: connected to "' + (connected || 'unknown') + '", not an approved mailbox. Nothing was read, marked or sent.');
}
return $('YOUR EMAIL TRIGGER STEP NAME').all();
```
Then connect the rest of your workflow after "Approved mailbox only".

**Test it:** run it once with the right login (it passes) and check that the Code step really lists your address.
A wrong mailbox shows as a red run with the word BLOCKED on n8n's Executions page.
