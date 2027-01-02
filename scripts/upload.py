import json, os, sys, urllib.request, urllib.parse
pid = sys.argv[1]; d = f"posts/{pid}"
res = {"id": pid}
def save(): json.dump(res, open("result.json", "w"), ensure_ascii=False, indent=1)
try:
    meta = json.load(open(f"{d}/meta.json"))
    tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()))["access_token"]
    body = {"snippet": {"title": open(f"{d}/yt_title.txt").read().strip()[:100],
                        "description": open(f"{d}/yt_desc.txt").read().strip()[:5000],
                        "categoryId": meta.get("category", "26"), "defaultLanguage": "ko"},
            "status": {"privacyStatus": meta.get("yt_privacy", "private"), "selfDeclaredMadeForKids": False}}
    if meta.get("publish_at"):  # 예약 공개: 비공개로 올려 두면 유튜브가 그 시각에 공개한다
        body["status"].update(privacyStatus="private", publishAt=meta["publish_at"])
    vid = open(f"{d}/video.mp4", "rb").read()
    r = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(body).encode(), method="POST", headers={"Authorization": f"Bearer {tok}",
        "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(vid))})
    loc = urllib.request.urlopen(r).headers["Location"]
    up = json.load(urllib.request.urlopen(urllib.request.Request(loc, data=vid, method="PUT", headers={"Content-Type": "video/mp4"})))
    long = meta.get("format") == "long"
    url = f"https://youtube.com/watch?v={up['id']}" if long else f"https://youtube.com/shorts/{up['id']}"
    res.update(youtube={"id": up["id"], "url": url, "privacy": up["status"]["privacyStatus"], **({"publish_at": up["status"].get("publishAt")} if meta.get("publish_at") else {})})
    th = f"{d}/thumbnail.png"
    if os.path.exists(th):  # 썸네일(롱폼): 실패해도 업로드는 성공으로 둔다
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={up['id']}",
                data=open(th, "rb").read(), method="POST", headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/png"}))
            res["thumbnail"] = "ok"
        except urllib.error.HTTPError as e:
            res["thumbnail"] = f"failed {e.code} {e.read().decode()[:300]}"
    print("OK", res["youtube"]["url"])
except urllib.error.HTTPError as e:
    res["error"] = f"{e.code} {e.read().decode()[:800]}"; print("::error::" + res["error"]); save(); sys.exit(1)
except Exception as e:
    res["error"] = repr(e); print("::error::" + res["error"]); save(); sys.exit(1)
save()
