# Ljud – referens (läses vid behov, inte inför varje film)

Flyttat ur `skills/ljud/SKILL.md` 2026-12-09. Loudness kontrolleras automatiskt av `scripts/qa_video.py` när en version
sparas och av `edit-renderer/src/qa.js` i molnklippen.

## 1. Loudness och toppar vid leverans

| Mål | Integrerat | True peak |
|---|---|---|
| **Sociala medier/webb (vår standard)** | **-14 LUFS** | **≤ -1 dBTP** (motorn: -1,5) |
| Spotify / YouTube | -14 LUFS (YouTube sänker bara, höjer aldrig) | -1 dBTP |
| TikTok / Instagram | Ingen publicerad spec – använd -14 och provladda | -1 dBTP |
| Apple Music | -16 LUFS | -1 dBTP |
| AES TD1008 (strömmat ljud) | tal -18, musik -16 LUFS | – |
| Broadcast EBU R128 | -23 LUFS | -1 dBTP |
| Netflix | -27 LKFS (dialoggrindat) | -2 dBTP |

- Normalisera med **två-pass `loudnorm` och `linear=true`**: hela mixen höjs lika mycket, så balansen bevaras (se 9).
- **Normalisera inte ett glest spår** (några enstaka effekter utan musik eller tal) till -14 – det drar upp effekterna orimligt.
  Leverera det på sin nivå och normalisera först när musik eller tal bär ljudet.
- Motorns QA (`edit-renderer/src/qa.js`) varnar när nivån avviker mer än 1 LU från målet och när toppen går över -0,5 dBTP.

## 2. Mätkommandon

```bash
# Integrerad loudness, LRA och topp för en färdig fil
ffmpeg -hide_banner -nostats -i film.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E " I:|LRA:|Peak:"

# Två-pass loudnorm: mät först …
ffmpeg -hide_banner -nostats -i mix.wav -af loudnorm=I=-14:TP=-1.0:LRA=20:print_format=json -f null -
# … och använd sedan värdena (input_i, input_tp, input_lra, input_thresh, target_offset) med linear=true
ffmpeg -i video.mp4 -i mix.wav -filter:a "loudnorm=I=-14:TP=-1.0:LRA=20:measured_I=…:measured_TP=…:measured_LRA=…:measured_thresh=…:offset=…:linear=true" -c:v copy -c:a aac -b:a 256k ut.mp4
```

Nivå per moment (Python): RMS i 50 ms-fönster runt varje händelse; jämför hjältljud, effekter och musik.
Ansats: första punkten där energin (kvadrat, glidande 5 ms) passerar ~2–5 % av max. Takt: spektralt flöde, testa faser för känd period.
Takt och fas i en låt: `node .claude/skills/animate/tools/beats.mjs <låt.wav> <utkatalog>` (tempo, slag, takter, starkaste träffar, tysta partier).
Motorns egen mixning och QA: `edit-renderer/src/finish.js` och `edit-renderer/src/qa.js`.

## 3. Källor

- Loudness per plattform: [Fora Soft – LUFS targets per platform 2026](https://www.forasoft.com/learn/audio-for-video/articles-audio/lufs-targets-per-platform-2026),
  [OpenClip – LUFS targets](https://openclip.app/learn/audio-normalization), [AES TD1008 (Production Advice)](https://productionadvice.co.uk/td1008/),
  [Telos – loudness för strömmat ljud](https://docs.telosalliance.com/docs/understanding-loudness-for-streaming-audio)
- Netflix: [Sound Mix Specifications & Best Practices](https://backlothelp.netflix.com/hc/en-us/articles/360001794307-Netflix-Sound-Mix-Specifications-Best-Practices-v1-5)
- Synk: [ITU-R BT.1359 toleransfönster (Fora Soft)](https://www.forasoft.com/learn/audio-for-video/articles-audio/lip-sync-itu-r-bt-1359-tolerance-windows),
  [TV Technology – A/V sync, how bad is bad](https://www.tvtechnology.com/opinions/av-synchronization-how-bad-is-bad)
- Musik till bild: [PremiumBeat – snyggt slut på musiken](https://www.premiumbeat.com/blog/cap-your-music-tracks-for-a-smooth-ending/),
  [Storyblocks – klippa på slaget](https://www.storyblocks.com/resources/wp-json/wp/v2/tutorial/25313),
  [Musikklipp som känns avsiktliga](https://davinciresolve21.com/blog/how-to-make-a-music-edit-sound-intentional)
- Ducking: [Corel – audio ducking](https://learn.corel.com/tutorials/pinnacle-use-audio-ducking/),
  [DaVinci Resolve – ducka musik under dialog](https://tryuncle.com/learn/davinci-resolve/how-to-duck-background-music-under-dialogue-in-davinci-resolve)
- Mobilhögtalare: [Varför mixen låter annorlunda i telefonen](https://sounddesign.irpr.agency/guides/why-does-my-mix-sound-different-on-phone/),
  [Varför basen försvinner](https://loststoriesacademy.com/blogs-and-tutorials/why-your-bass-disappears-on-speakers)
- Lager och "less is more": [IRPR – layering](https://sounddesign.irpr.agency/glossary/layering/),
  [Krotos – sound design i film](https://krotos.studio/blog/what-is-sound-design-in-film)
- Filmljudets principer: [Randy Thom – Designing a Movie for Sound](https://filmsound.org/articles/designing_for_sound.htm),
  [Walter Murch om lagen om två och en halv](https://sound.krotosaudio.com/?p=1418)
- Plattformar: [TikTok – Commercial Music Library](https://ads.tiktok.com/business/zh/blog/audio-library-royalty-free-music),
  [Social Media Today – TikToks musikregler för företag](https://www.socialmediatoday.com/news/tiktok-changes-rules-on-music-usage-by-businesses/577734/),
  [Meta – video utan ljud (sammanställning)](https://www.jumpfly.com/blog/video-best-practices-for-meta-ads-maximizing-your-campaigns-impact/)
- Licenser: [Mixkit License](https://mixkit.co/license/), [Pixabay FAQ](https://pixabay.com/service/faq/),
  [Sonniss GDC 2026](https://rekkerd.org/sonniss-releases-gdc-2026-game-audio-bundle/), [Freesound (licenser)](https://en.wikipedia.org/wiki/Freesound)
