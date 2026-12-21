# Tech news reel prompt (free AI chat ke liye)

Ye prompt kisi bhi free AI chat mein paste karo. `[NEWS]` mein khabar ki 3-5 pakki baatein likho aur
`[SOURCE 1]`, `[SOURCE 2]` mein do alag news sites ke link. AI tumhe script, scene list aur caption dega.

> Facts pehle khud 2 alag sources se check karo. AI ko sirf wahi baatein do jo dono sources mein hain.
> AI se khabar "dhoondhne" ko mat bolo: wo purani ya galat news bana sakta hai.

---

```text
You are a script writer for a 30-45 second vertical tech-news Short (YouTube Shorts / Instagram Reels) for software developers and job seekers. Simple English.

FACTS (each one is confirmed by both sources below):
[NEWS]
SOURCE 1: [SOURCE 1]
SOURCE 2: [SOURCE 2]

Rules for you:
1. Use ONLY the facts above. Do not add numbers, dates, causes or quotes that are not in my facts.
   If a cause is not confirmed in my facts, say "cause not confirmed".
2. Line 1 (the hook) must hit the viewer personally (their bank, app, job, salary...), under 15 words, no greeting.
3. Then 3-5 short lines with the facts, one idea per line.
4. Then one line: "What this means for you as a developer" (a practical lesson, no fake stats).
5. Last line: a question that makes people comment (A or B, or "has this happened to you?").
6. Total 80-120 spoken words.

Give me exactly 3 parts:

PART 1 - SCRIPT
A numbered list. Each line: the spoken sentence, then " | " then a short on-screen caption (max 10 words, key word in CAPS).

PART 2 - SCENE LIST
For each script line, one scene: what is on screen (example: "status board: 3 services, red DOWN badges", "big number card", "timeline", "question card with 2 options"). Text, icons and simple shapes only. No company logos, no real photos.

PART 3 - CAPTION
- A title under 60 characters with one number.
- A 2-line description: line 1 = what happened in one sentence, line 2 = "Sources: <site 1>, <site 2>".
- 4 hashtags plus #Shorts.
```

---

Steps jo hum khud follow karte hain:
1. News + 2 sources (facts dono mein ho tabhi lo)
2. Ye prompt → script
3. Free voice (jaise Kokoro, offline, open-source)
4. Template (hum Remotion use karte hain: React code se video)
5. Render 1080x1920 + caption
- [ ] Video pe "AI se bana" disclosure on rakho.
