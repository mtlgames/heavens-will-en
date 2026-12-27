# Glossary - Heaven's Will

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san). Name order: Western (given name first).
- Romanisation source: official English names, else an earlier fan patch (none found), else Hepburn without macrons.
- Credits: English.
- Abbreviations: full names and terms everywhere; prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?
- `[0000]` is a short pause before the next character: `[0000]・[0000]・[0000]・` is a slowly typed ellipsis,
  written `[0000].[0000].[0000].` in English, as many times as in the Japanese. Other digits are plain text: `THX7021`.
- In batch and fix files write that ellipsis as `…`; `batches.py` turns it into the codes and wraps the text.
- Character voices and fixed phrasings: `docs/style-reference.md`.

## Characters
Card numbers match `c_statusNNN.gim` and `script/dialogue/cNN_*.tsv`; most subjects introduce themselves as
"THX####, <name>". Ness, the player, has no card. Character 47's card is blank; the name is from her own lines.

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ネス | Ness |  | the player, male, says 僕 and, alone, 俺 | |
| ティア | Tia |  | 1, female | |
| ヒース | Heath |  | 2, male | |
| タリフ | Tarif |  | 3, male | |
| タラ | Tara |  | 4, female | |
| リル | Rill |  | 5, male | |
| ドリー | Dolly |  | 6, female | |
| ミュエ | Mue |  | 7, male | |
| ダリル | Daryl |  | 8, female | |
| トミー | Tommy |  | 9, male | |
| レイコ | Reiko |  | 10, female | |
| サリー | Sally |  | 11, female | |
| ラファ | Rafa |  | 12, female | |
| マシュー | Matthew |  | 13, male | |
| ヒュー | Hugh |  | 14, male | |
| ベン | Ben |  | 15, male | |
| イライザ | Eliza |  | 16, female | |
| ロブ | Rob |  | 17, male | |
| ルパー | Luper |  | 18, male | |
| レネ | Rene |  | 19, female | |
| ローズ | Rose |  | 20, female | |
| バリー | Barry |  | 21, male | |
| アマンダ | Amanda |  | 22, female | |
| トシ | Toshi |  | 23, male | |
| エリカ | Erica |  | 24, female | |
| マイク | Mike |  | 25, male | |
| ポール | Paul |  | 26, male | |
| ジーナ | Gina |  | 27, female | |
| ノア | Noah |  | 28, male | |
| ヘレン | Helen |  | 29, female | |
| ギャレット | Garrett |  | 30, male, talks in a feminine, teasing way | |
| ジョル | Jor |  | 31, male | |
| ロビン | Robin |  | 32, female | |
| ニオ | Nio |  | 33, male | |
| ホリー | Holly |  | 34, female | |
| トマス | Thomas |  | 35, male | |
| ゼク | Zek |  | 36, male | |
| キップ | Kip |  | 37, male | |
| ユウコ | Yuko |  | 38, female | |
| ミシェル | Michelle |  | 39, female | |
| アーリー | Arlie |  | 40, female | |
| ジミー | Jimmy |  | 41, male | |
| エミー | Emmy |  | 42, female | |
| ジム | Jim |  | 43, male | |
| ウィン | Wynn |  | 44, male | |
| ジェリー | Jerri |  | 45, female | |
| エマ | Emma |  | 46, female | |
| マリー | Marie |  | 47, female | |
| ガイ | Guy |  | 48, male | |
| ココロ | Kokoro |  | 49, male | |
| マット | Matt |  | 50, male | |
| カオリ | Kaori |  | 51, female | |
| ファラ | Farah |  | 52, female | |
| アギ | Agi |  | 53, male | |
| パーエル | Pael |  | 54, male | |
| エイミー | Amy |  | 55, female | |
| ハンナ | Hannah |  | 56, female | |
| オーランド | Orlando |  | 57, male | |
| ジュゼ | Jose |  | 58, male | |
| トビー | Toby |  | 59, male; his own line d1833 says ビート (Beat): keep it there | |
| フォニカ | Phonica |  | 60, female | |
| ビート | Beat |  | what character 59 calls himself in d1833 | |
| バタフライ | Butterfly |  | the masked man who runs the "game" | |
| ドクター・メンゲレ / メンゲル博士 / ドクターメンゲレ | Dr. Mengele |  | EOs believe he is Butterfly; the true ending says otherwise (docs/synopsis.md) | Doctor Mengele, Mengel |
| ヘイデン | Hayden |  | what Luper first calls Agi | |
| ヨゼフ・レイ・メンゲレ | Josef Rei Mengele |  | his full name | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ＥＯ | EO |  | エクスペリメント・オブジェクト, the captive subjects | |
| エクスペリメント・オブジェクト | Experiment Object |  | | |
| サバイバルゲーム | survival game |  | | |
| バタフライゲーム | Butterfly Game |  | | |
| ガンブルー | Gun Blue |  | ability (card: VM GUN BLUE) | |
| ガンレッド | Gun Red |  | | |
| ソードブルー | Sword Blue |  | ability (card: GN SWORD BLUE) | |
| ソードレッド | Sword Red |  | | |
| ショックウェーブブルー | Shock Wave Blue |  | ability (card: SHOCK-WAVE BLUE) | |
| ショックウェーブレッド | Shock Wave Red |  | | |
| ミミック | mimic |  | enemy type | |
| クローン | clone |  | | |
| スーパーソルジャー | super soldier |  | | |
| ゼロポイント・エネルギー | zero-point energy |  | | |
| ＯＶＥＲ　ＵＮＩＴＹ | OVER UNITY |  | written in capitals | |
| ＯＲＩＺＯＮ / オリゾン | ORIZON |  | arms maker | |
| ハイパーシリンダー | Hyper Cylinder |  | the underground tower | |
| ハンドショックウェーブ | Hand Shock Wave |  | Ness's wrist weapon | |
| マップ | Map |  | ability: remote viewing of the floor | |
| レーダー | Radar |  | ability: detection | |
| ディフェンス | Defense |  | ability: strengthens the bodysuit | Defence |
| ボディースーツ | bodysuit |  | | body suit |
| 防護バリアー | protective barrier |  | what closes each cell | |
| スーパーソルジャー計画 | Super Soldier Project |  | | |
| ＳＳ計画 / SS計画 | SS Project |  | the same project, in the movies | |
| 死の商人 | merchants of death / merchant of death |  | arms dealers | |
| 軍産複合体 | military-industrial complex |  | | |
| 能力者 | ability |  | "I have the X ability", "do you have an ability too?" | ability user, esper, psychic |

## Decisions from earlier batches
(none yet)
