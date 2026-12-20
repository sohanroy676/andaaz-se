// An emoji for the cook's exclamations and vague amounts. Decoration only: the label is the
// cook's own words and nothing is shown unless they were spoken.
const CUES: [string, string][] = [
  ['jab tak|जब तक', '⏳'],
  ['thod[aie]|थोड़[ाीे]', '🤏'],
  ['itn[aie]|इतन[ाीे]', '👐'],
  ['andaa?z[a-z]*|अंदाज़?[ाे]?', '🎯'],
  ["don't|careful|dhyan|ध्यान", '⚠️'],
  ['you have to try|must try|zaroor|ज़रूर', '👉'],
  ['so good|delicious|yummy|perfect|wow|wah|mazedaar|वाह|मज़ेदार', '😋'],
  ["that's it|that is it|are ready|ho gaya|tayyar|तैयार", '🎉'],
  ["let's get started|hello|hi everyone|namaste|नमस्ते", '👋'],
  ['thanks for watching|see you|bye|alvida|अलविदा', '🙏'],
]

export function reactionFor(text: string): { emoji: string; words: string } | null {
  const said = text.normalize('NFC')
  for (const [cue, emoji] of CUES) {
    // The cue and the word after it, for example "thoda sa".
    const pattern = `(?<![\\p{L}\\p{M}])(?:${cue.normalize('NFC')})(?![\\p{L}])(?:\\s+[^\\s,.?!।]+)?`
    const hit = said.match(new RegExp(pattern, 'iu'))
    if (hit) return { emoji, words: hit[0] }
  }
  if (said.trim().endsWith('!')) return { emoji: '✨', words: said.trim() }
  return null
}
