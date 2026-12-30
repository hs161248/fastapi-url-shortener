# URL Shortener

Create short links, redirect visitors and see how often each link was used.
This is a local portfolio project. Anyone who can reach the API can list and
delete links, so keep it on localhost until you add access controls.

## Set up PostgreSQL in DBeaver

Install Python 3.10 or newer, PostgreSQL, DBeaver and Bruno. Start your local
PostgreSQL service. DBeaver connects to the server, so you need both installed.

1. In DBeaver choose **New Database Connection → PostgreSQL**. Enter host
   `127.0.0.1`, port `5432`, database `postgres` and your local administrator
   credentials. Accept the driver download if prompted. Click **Test Connection**
   and then **Finish**.
2. Open a SQL editor on that connection. Enable auto-commit and execute each
   statement separately with Ctrl+Enter. Database creation must run outside a
   transaction. These credentials match the local demo in `.env.example`.

   ```sql
   CREATE ROLE shortener LOGIN PASSWORD 'local_demo_42';
   CREATE DATABASE shortener OWNER shortener;
   ```

3. Make a second PostgreSQL connection with the same host and port. Use
   `shortener` for both database and username, and `local_demo_42` for the
   password. Test and finish. Use a private password and update `.env` if you
   work on a shared machine.
4. Open a new SQL editor on the second connection. Paste the contents of
   [schema.sql](schema.sql) and run **Execute SQL Script** (Alt+X).
   Refresh **Schemas → public → Tables**. You should see `urls`.
   PostgreSQL creates an index automatically for the unique short code.

## Run the API

From the directory containing this README, on macOS or Linux run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload
```

On Windows with PowerShell run

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). If your connection differs,
edit `DATABASE_URL` in `.env` and restart Uvicorn. Percent-encode special
characters in the password. `BASE_URL` controls the links returned to clients.
A 503 usually means the server is down or the credentials are wrong. If the
table is missing, verify you ran the script in the shortener database.

## Try it in Bruno

Choose **Open Collection** and select the [bruno](bruno/) directory containing
`bruno.json`. No environment selection is needed. Send the requests in order.

1. **Shorten** sends `POST /shorten`. Expect 201 with a short URL ending in
   `/demo42` and zero clicks. Send it again to check the 409 response.
2. **Redirect** sends `GET /demo42`. In the request settings turn off
   **Follow Redirects** if enabled. Check for **307 Temporary Redirect** and
   `Location: https://example.com/`. Each send adds one click.
3. **Stats** sends `GET /stats/demo42`. Compare the count with this query in
   DBeaver before deleting the link. Rerun it after another redirect.

   ```sql
   SELECT short_code, original_url, clicks, created_at, expires_at
   FROM urls
   WHERE short_code = 'demo42';
   ```

4. **List** sends `GET /urls?skip=0&limit=10`. Results are newest first.
   Skip defaults to 0 and limit defaults to 20 (1–100 allowed).
5. **Delete** sends `DELETE /urls/demo42`. Expect 204 with an empty body.
   Redirect and Stats now return 404. You can run the collection again.

## Other cases to try

Send this JSON to `POST /shorten` for a random seven-character Base62 code.

```json
{
  "original_url": "https://docs.python.org/3/library/secrets.html"
}
```

Use the returned code in the other requests instead of demo42. Custom aliases
are case-sensitive and allow 1–10 ASCII letters, digits, hyphens or underscores.
The names docs, redoc, urls, stats and shorten are reserved. Invalid aliases
and destinations outside HTTP or HTTPS return 422.

Omit `expires_at` for a permanent link. The API stores UTC in PostgreSQL
TIMESTAMP columns, treats input without an offset as UTC and returns UTC
with a Z suffix. To test expiration, create demo42 with
`"expires_at": "2000-01-01T00:00:00Z"`. Redirect returns 410 and the count
stays at zero. The Bruno redirect assertion expects 307 for the normal run,
so it will fail intentionally in this test. Expired links remain visible in
Stats and List until deleted.
