// Which drawing fits what a step says.
export type Art = 'pan' | 'bowl' | 'board' | 'pour' | 'plate' | 'basket'

// First match wins, so the more specific actions come first. English and Hindi.
const CUES: [RegExp, Art][] = [
  [/\b(slice|chop|cut|grate|peel|unwrap)|काट|कद्दूकस/i, 'board'],
  [/\b(whisk|beat|mix until|knead|crack)|फेंट|गूंथ/i, 'bowl'],
  [/\b(heat|fry|toast|cook|simmer|boil|roast|pan|stir)|गरम|भून|तल|पका|उबाल/i, 'pan'],
  [/\b(serve|assemble|top|sandwich|plate|garnish)|परोस|सजा/i, 'plate'],
  [/\b(pour|add)|डाल|मिला/i, 'pour'],
]

export function artFor(text: string): Art {
  return CUES.find(([cue]) => cue.test(text))?.[1] ?? 'basket'
}
