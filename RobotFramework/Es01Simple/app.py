from flask import Flask, Response, request

app = Flask(__name__)

LOGIN_PAGE = """<!doctype html><html><body>
<form method="post" action="/login">
<label for="username">Username</label><input id="username" name="username">
<label for="password">Password</label><input id="password" name="password">
<button type="submit">Login</button>
</form>
<div id="result"></div>
</body></html>"""


@app.get("/login")
def login_page():
    return Response(LOGIN_PAGE, mimetype="text/html")


@app.post("/login")
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    if username == "tomsmith" and password == "SuperSecretPassword!":
        return Response("<div id='success' class='flash success'>You logged into a secure area!</div>", mimetype="text/html")
    return Response("<div id='error' class='flash error'>Login fallito</div>", mimetype="text/html")


@app.get("/health")
def health():
    return {"status": "ok"}
