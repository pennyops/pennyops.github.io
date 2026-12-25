#!/usr/bin/env python3
"""After a weekly build: add the newest poidh-weekly issue to sitemap.xml (if missing) and,
with --ping, tell IndexNow about the new URLs. Run from the repo root.
The IndexNow key is the public key file served at the site root (<key>.txt containing <key>)."""
import glob, json, os, re, sys, urllib.request, datetime

HOST = "pennyops.github.io"
BASE = "https://" + HOST
SM = "sitemap.xml"


def newest_issue():
    ds = sorted(d for d in glob.glob("poidh-weekly/20??-??-??") if os.path.isfile(d + "/index.html"))
    return os.path.basename(ds[-1]) if ds else None


def add_to_sitemap(issue):
    today = datetime.date.today().isoformat()
    sm = open(SM).read()
    urls = [BASE + "/poidh-weekly/" + issue + "/"]
    added = []
    for u in urls:
        if "<loc>%s</loc>" % u not in sm:
            sm = sm.replace("</urlset>", "<url><loc>%s</loc><lastmod>%s</lastmod><priority>0.6</priority></url>\n</urlset>" % (u, today))
            added.append(u)
    idx = BASE + "/poidh-weekly/"
    sm = re.sub(r"(<loc>%s</loc><lastmod>)[0-9-]+(</lastmod>)" % re.escape(idx), r"\g<1>%s\g<2>" % today, sm)
    open(SM, "w").write(sm)
    return added + [idx]


def key():
    for f in glob.glob("*.txt"):
        name = os.path.basename(f)[:-4]
        if re.fullmatch(r"[0-9a-fA-F]{8,128}", name) and open(f).read().strip() == name:
            return name
    return None


def ping(urls):
    k = key()
    if not k:
        print("no IndexNow key file; skip ping")
        return
    body = json.dumps({"host": HOST, "key": k, "keyLocation": "%s/%s.txt" % (BASE, k), "urlList": urls}).encode()
    for ep in ("https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow"):
        try:
            r = urllib.request.urlopen(urllib.request.Request(ep, data=body, headers={"Content-Type": "application/json; charset=utf-8"}), timeout=30)
            print(ep, r.status)
        except Exception as e:
            print(ep, "ERR", e)


if __name__ == "__main__":
    issue = newest_issue()
    if not issue:
        sys.exit("no issue found")
    urls = add_to_sitemap(issue)
    print("sitemap ok:", issue, urls)
    if "--ping" in sys.argv:
        ping(urls)
