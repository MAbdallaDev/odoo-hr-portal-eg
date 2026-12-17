# Quickstart: Request types (catalog configuration)

Manual validation with the brief §13 personas (password `demo`, demo database only). Run every
command from the repository root inside WSL.

## Prerequisites

- Specs 001 and 002 are done (Makefile, `hr_portal_eg` with groups and personas).
- Tasks of `tasks.md` are ticked.

## 1. Automated tests

```bash
make test ADDON=hr_portal_eg_request
make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestTypeSecurity
make lint
```

Expected: all tests pass, the log check reports no `WARNING`/`ERROR`, lint is clean.

## 2. Demo database

```bash
make demo
make run DB=hrp_demo
```

Open `http://localhost:8020/web/login`.

## 3. Configuration as HR officer (hala / demo)

1. Menu **Requests > Configuration > Request Types**: the kanban shows four types (Business trip,
   Purchase request, IT access request, Salary/employment certificate letter) with their icons.
   With specs 016/017 installed, Attendance correction, Overtime request and Borrow item also
   appear.
2. Open **Business trip**: tab *Form* shows Dates `Required`, Location `Required`, Description
   `Required` with label "Purpose of the trip", others `Hidden`; tab *Approval* lists "Direct
   manager" then "HR officers"; *Fulfilment* is "No fulfilment"; *Employee May Cancel* is "Until
   final approval".
3. Create a type "Test card" in category Travel without steps and save: error "An active request
   type needs at least one approval step." Add a step "Specific user" without user: error "Select
   the approver user of each 'Specific user' step." Select Omar: saves.
4. Set *Icon* to `<b>x</b>`: error "The icon must be a Font Awesome class such as fa-plane."
5. Set amount minimum 500 and maximum 100: error "The minimum amount cannot be greater than the
   maximum amount."
6. Set attachments max count 11: error "Attachments: allow between 1 and 10 files of 1 to 25 MB
   each."
7. Set fulfilment "Specific users" with no user: error "Select at least one fulfilment user."
8. Restrict *Departments* to Sales: the list column *Eligibility* shows "1 department(s), 0 job
   position(s)".
9. Switch the user language to Arabic, edit the name of "Business trip": the Arabic value is stored
   separately (translation dialog).
10. Duplicate "Business trip": the copy "Business trip (copy)" has the same two steps.
11. Archive "Test card": it disappears from the kanban (filter *Archived* shows it).
12. Menu **Requests > Configuration > Categories**: try to delete "Travel" (it has types): Odoo
    refuses the deletion; archiving works.

## 4. Negative security checks

1. Log in as **karim** (internal, not officer): menu **Requests** is visible, **Configuration** is
   not. Opening `/odoo/action-hr_portal_eg_request.action_hpe_request_type` shows the types read
   only (no *New* button, fields not editable).
2. Log in as **mona** (portal employee) and open, in the same browser,
   `http://localhost:8020/web/dataset/call_kw` with the browser console:

   ```js
   await fetch('/web/dataset/call_kw/hr.portal.request.type/search_read', {method: 'POST',
     headers: {'Content-Type': 'application/json'},
     body: JSON.stringify({jsonrpc: '2.0', method: 'call', params: {model: 'hr.portal.request.type',
     method: 'search_read', args: [[], ['name']], kwargs: {}}})}).then(r => r.json())
   ```

   Expected: an `error` whose `data.name` is `odoo.exceptions.AccessError`.
3. Repeat step 2 as **sara.customer**: same access error.
4. As **mona**, open `/web/image/hr.portal.request.type/<id of Business trip>/image_128` after
   uploading an image as Hala: the placeholder image is returned, not the uploaded image.
5. As **hala** with only Nile Heights Developments selected in the company switcher, a type created in Nile
   Heights KSA by an administrator is not listed.
