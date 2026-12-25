# Decisions

User decisions are in docs/PLAN.md ("Decisions made by the user"). Decisions taken while working
unattended go here, each with how to reverse it.

## 2026-12-25 (unattended)
- Letters: DejaVu Sans Bold drawn over the least-used kanji of the game's own font sheets, natural widths (tools/latin.py). Reverse: other font file in tools/latin.py.
- Ranks: dialogue follows the One Year War PS2 glossary (Captain Char after promotion, user 2026-12-23). The game's rank LABEL for everybody is one ladder
  (Major, Lt. Colonel, Colonel ...), so Char's data page shows "Colonel" while people call him Captain. For the user to confirm. Reverse: rank strings in script/en/ovl*.json.
- Translation done in batches by helper agents with docs/translation_brief.md + docs/GLOSSARY.md + script/names.tsv, checked by tools afterwards.
- Our code sits at 0x5B0000-0x680000, loaded by the ELF's unused 6th program header (tools/subs.py). Reverse: leave out subs.build / subs.start in tools/build.py.
- Short rank labels in lists (Cpl. Sgt. SMaj Ens. LtJG Lt. Maj. LCol Col. MGen LGen Gen.). Reverse: script/en/addr.json, ovl1.json.
- Corps 機動性 = Mobility, 隠密性 = Stealth; unit 運動性 = Agility. Stratagems: Surprise, Night Raid, Raid, Blitz, Lie Low, Preempt, Ambush. Reverse: search in script/en.
- Development plans are "Develop a ..." (max 34 letters, script/tables.tsv kind "plan"). 統合整備計画 = United Maintenance Plan.
- Staff roll: English names; some readings are guesses (Mari Anze, Kyonosuke Kami, Yasushi Umura, Toshiaki Toyoda, Shuji Watanabe). Reverse: script/en/roll.txt.
- Movie subtitles: times from Whisper large-v3; its mishearings corrected from context and known lines (ルーム = Loum, レベル = Revil, レギン = Degwin, モクバ = Trojan Horse,
  戦いは勝つだよ姉貴 = "War is all about numbers, Brother!", 後世の時 = 攻勢の時 "the time to strike", 重利 = 蹂躙 "overrun"). Two lines in M00_M03 from the anime model.
- The title cards of the trailer M00_M00 are translated as subtitles. Reverse: remove its block in script/subs/movies.txt.

## 2026-12-25, later
- **Faction names (user, 2026-12-25): Legitimate Zeon (正統ジオン), Zeon Reborn (新生ジオン).** This game's text never names them; docs/GLOSSARY.md follows. Scenario title 復活のジオン renamed
  "Zeon Revived" so that it is not confused with the faction. Reverse: 52f998 in script/en/ovl3.json.
- Ending results: 判定敗北 / 判定勝利 = "Defeat / Victory by Decision", 特別 = "Special". Reverse: script/en/end3.json.
- 88 event files that the original disc holds packed twice are stored packed once: the game's loader unpacks once only. Reverse: tools/script.py + work/raw.
- Movie lines that only large-v2 / large-v3-turbo heard were added (M00_M03, M00_M07, M00_M12, M00_M21, M01_M37, M01_M38), with fixed times. Reverse: the "=" lines in script/subs/movies.txt.
- The copyright line on the title screen stays as in the original (as in the sister projects).
- Name entry has English letters instead of kana, one byte each, still 7 at most. Reverse: the name-entry lines in tools/build.py.
- Unchanged contents keep their original packed bytes (tools/splice.py). Reverse: sd0.pack in tools/disc.py _pack.
- Spellings checked online (user, 2026-12-25: go by online sources, else keep ours): "Gabby Hazard" (Bandai's kits; was Gaby). Found as we have them: Lydo Wolf, Robert Gilliam, Thomas Kurtz,
  Masaya Nakagawa, Vinson Plan, Hervic, Libot Colony (Sunrise). Nothing found for Vic Wellington: kept.
- **GitHub repo (user, 2026-12-25): github.com/shadwolf-labs/gundam-gihren-warforzeon-ps2-en.** Used only at release.
- Char: rank label "Colonel" on his data page and "Captain Char" in speech both stay (user, 2026-12-25).
