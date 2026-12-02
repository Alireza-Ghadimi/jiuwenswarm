"""Authenticate a fresh browser context using Magento's standard customer login form."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import requests


class CustomerForm(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.action = None
        self.form_key = None
        self.inside = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "form":
            self.inside = attributes.get("id") == "login-form"
            if self.inside:
                self.action = attributes.get("action")
        if self.inside and tag == "input" and attributes.get("name") == "form_key":
            self.form_key = attributes.get("value")

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False


def authenticate(instance, site, page, origin, port):
    if site != "shopping" or instance.urls[site].rstrip("/") != origin.rstrip("/"):
        raise ValueError("Expected the pinned Shopping origin")
    account = instance.credentials[site]
    with requests.Session() as client:
        login = client.get(origin + "/customer/account/login/", timeout=120)
        login.raise_for_status()
        if login.headers.get("X-Experiment-Replica") != str(port):
            raise ValueError("Login page came from the wrong replica")
        form = CustomerForm()
        form.feed(login.text)
        target = urlsplit(urljoin(login.url, form.action or ""))
        if not form.form_key or target.netloc != urlsplit(origin).netloc or "/customer/account/loginPost" not in target.path:
            raise ValueError("Magento customer login form has no same-origin action or form key")
        result = client.post(target.geturl(), data={"form_key":form.form_key, "login[username]":account["username"],
                             "login[password]":account["password"]}, allow_redirects=False, timeout=180)
        if result.status_code not in (302,303) or result.headers.get("X-Experiment-Replica") != str(port):
            raise ValueError("Magento customer login did not redirect on the assigned replica")
        response = client.get(origin + "/customer/section/load/?sections=customer", timeout=120)
        response.raise_for_status()
        if response.headers.get("X-Experiment-Replica") != str(port) or not response.json().get("customer",{}).get("firstname"):
            raise ValueError("Magento did not authenticate the benchmark customer")
        cookies = []
        for cookie in client.cookies:
            attrs = {k.lower():v for k,v in cookie._rest.items()}
            entry = {"name":cookie.name,"value":cookie.value,"domain":cookie.domain.lstrip("."),
                     "path":cookie.path,"secure":cookie.secure,"httpOnly":"httponly" in attrs}
            if cookie.expires:
                entry["expires"] = cookie.expires
            same = (attrs.get("samesite") or "").capitalize()
            if same in {"Strict","Lax","None"}:
                entry["sameSite"] = same
            cookies.append(entry)
        page.context.add_cookies(cookies)
