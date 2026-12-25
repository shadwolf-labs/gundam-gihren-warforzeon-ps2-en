# Translation brief - for helpers and for reference

Game: *Mobile Suit Gundam: Gihren's Ambition - War for Zeon Independence* (PS2, 2002): a strategy game of the One Year War (U.C. 0079).
The player commands a side (Zeon, the Federation, or a breakaway faction), moves corps on area maps, researches and builds machines, and
answers his officers' proposals; many "what if" events. Read docs/GLOSSARY.md AND script/names.tsv first and use them exactly.

**Only write your own file `script/en/<batch>.json`.** No other file, no emulator, no builds, no downloads, no git.
Input `script/batches/<batch>.tsv`: id, max (see below), info, Japanese (`\n` = line break), in file order: neighbours are context.
Output: UTF-8 JSON object {"id": "English"} with EVERY id. Work through the file in pieces, writing real translations by hand
(no machine-made templates except for series of near-identical lines); a small Python script that holds your texts and dumps the JSON is fine.

Characters: plain ASCII only, 0x20-0x7E (no accents, no curly quotes, no Japanese). "..." for the ellipsis. Full-width digits -> normal digits.
Keep codes exactly as they are and keep all of them: %d %s %a %C %03d ..., *b *c*k *h *0i *1h *e (names or numbers the game fills in:
*b area, *h unit, *c person, *k rank after the name ("[*c*k]" -> "[*k *c]" is allowed if both codes stay), *e corps number).
Never write a new % or * of your own (write "percent" as in "+10 pct." only if the Japanese has the full-width ％ or ＋１０％: use "pct").
Never write a backslash except for \n in the JSON. Bracket style: ［X］ -> [X], 【X】 -> <X>, ※ -> "Note:", ・ list dots -> "- ", → -> "->", ○×△□ -> Circle / Cross / Triangle / Square.

By kind (first part of the batch name):
- ev: voiced dialogue in the event window. info = speaker (name if known) > listener. One paragraph, NO line breaks (the build wraps). max = most letters.
  Natural spoken English in the voice of the character: Gihren cold and grand, Dozle loud, Kycilia icy, Char cool and ironic, Ral a gruff
  veteran, Amuro young and tense, Bright strict, Kai cynical, Revil calm. If the line is a famous one, use its well-known rendering.
- dev: development proposals and reports by staff. Formal, compact. \n only between paragraphs (\n\n). max = most letters in total.
- help, cmd: manual pages / orders. Clear English of a game manual. Keep paragraph breaks (\n\n), lists and headings one per line; do not wrap lines
  yourself. max = most letters in total, and never more lines than fit (14 with wrapping at 52 letters). Title lines (short) stay short.
- enc: encyclopedia rows. The Japanese field is only the description text here (series and size are done by the build); its own line breaks are
  just wrapping: write ONE paragraph, encyclopedic, past tense for people, max = most letters. No double quotes (") - use '.
- end: ending narration, scrolls slowly: grand historical narrator. Keep blank lines between paragraphs; do not wrap yourself.
- ovl: menu and system strings. max = most letters PER LINE; keep the same number of lines or fewer, break lines yourself with \n. Leading or trailing spaces that
  only pad can go. Labels: Title Case, abbreviate sensibly (see glossary) rather than go over. Strings that are only rubbish: copy "" (empty).
Honest translation: say what the Japanese says; do not add, soften or explain. Names not in the lists: usual official English spelling, else simple
romanization, and list them in your report.

Finish with a Python check: every id present, no extra ids, ASCII only, same % and * codes as the Japanese, no line over max.
Report in under 12 lines: count, new names or terms you had to choose, unsure ids.
