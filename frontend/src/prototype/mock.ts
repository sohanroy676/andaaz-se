// Mock data for the slideshow prototype. UI only: nothing here comes from the backend.
// Times are seconds into a 185 s sample video and are scaled to the length of a picked file.

export type Art = 'ghee' | 'carrots' | 'milk' | 'sugar' | 'cardamom' | 'serve'

export interface MockAmount {
  name: string
  name_hi: string
  range: string
  said: string
  provenance: 'said' | 'seen' | 'inferred'
  emoji: string
}

export interface MockStep {
  n: number
  start: number
  end: number
  title: string
  text: string
  art: Art
  amounts: MockAmount[]
  quote: string
  lookFor: string | null
  heat: 'low' | 'medium' | 'high' | null
  time: string | null
  tip: string | null
}

export interface MockReaction {
  t: number
  emoji: string
  label: string
}

export interface MockCaption {
  start: number
  end: number
  text: string
}

export const SAMPLE_DURATION = 185

export const recipe = {
  title: 'Gajar ka halwa',
  title_hi: 'गाजर का हलवा',
  cook: 'Dadi',
  servings: 4,
  totalTime: '45-55 min',
}

export const steps: MockStep[] = [
  {
    n: 1, start: 0, end: 28, title: 'Warm the ghee',
    text: 'Heat a heavy kadhai on low and add the ghee.',
    art: 'ghee',
    amounts: [{ name: 'Ghee', name_hi: 'घी', range: '30-45 ml', said: 'thoda sa ghee', provenance: 'seen', emoji: '🧈' }],
    quote: 'Pehle thoda sa ghee daalo, zyada nahi.',
    lookFor: 'Ghee melts and starts to shimmer', heat: 'low', time: '1-2 min', tip: null,
  },
  {
    n: 2, start: 28, end: 70, title: 'Roast the carrots',
    text: 'Add the grated carrots and keep stirring until they turn a deeper orange.',
    art: 'carrots',
    amounts: [{ name: 'Carrots, grated', name_hi: 'गाजर', range: '1 kg', said: 'ek kilo gaajar', provenance: 'said', emoji: '🥕' }],
    quote: 'Jab tak rang gehra na ho jaaye, chalate raho.',
    lookFor: 'Colour goes from pale to deep orange', heat: 'medium', time: '8-10 min', tip: 'Go by the colour, not the clock.',
  },
  {
    n: 3, start: 70, end: 110, title: 'Simmer in milk',
    text: 'Pour in the milk and simmer, stirring now and then, until it is almost absorbed.',
    art: 'milk',
    amounts: [{ name: 'Full-fat milk', name_hi: 'दूध', range: '0.9-1 L', said: 'itna doodh', provenance: 'seen', emoji: '🥛' }],
    quote: 'Doodh itna daalo ki gaajar doob jaaye.',
    lookFor: 'Milk mostly gone, mixture looks thick', heat: 'medium', time: '20-25 min', tip: 'Scrape the sides so the milk solids mix back in.',
  },
  {
    n: 4, start: 110, end: 145, title: 'Sweeten it',
    text: 'Add the sugar and cook until the mixture leaves the sides of the pan.',
    art: 'sugar',
    amounts: [{ name: 'Sugar', name_hi: 'चीनी', range: '150-200 g', said: 'andaaz se cheeni', provenance: 'inferred', emoji: '🍬' }],
    quote: 'Cheeni andaaz se, jitna meetha pasand ho.',
    lookFor: 'Halwa pulls away from the kadhai', heat: 'medium', time: '5-8 min', tip: 'Sugar makes it loose again at first. That is normal.',
  },
  {
    n: 5, start: 145, end: 170, title: 'Cardamom and nuts',
    text: 'Stir in crushed cardamom and the chopped dry fruits.',
    art: 'cardamom',
    amounts: [
      { name: 'Cardamom', name_hi: 'इलायची', range: '4 pods', said: 'chaar elaichi', provenance: 'said', emoji: '💚' },
      { name: 'Cashew and almond', name_hi: 'काजू बादाम', range: '10-15 pieces', said: 'mutthi bhar', provenance: 'seen', emoji: '🥜' },
    ],
    quote: 'Chaar elaichi kooti hui, aur mutthi bhar kaju badam.',
    lookFor: null, heat: 'low', time: '1 min', tip: null,
  },
  {
    n: 6, start: 170, end: 185, title: 'Serve warm',
    text: 'Turn off the heat. Serve warm, garnished with a few more nuts.',
    art: 'serve',
    amounts: [],
    quote: 'Bas, tayyar hai. Garam garam khao!',
    lookFor: 'Glossy, deep orange and fragrant', heat: null, time: null, tip: 'Keeps 4-5 days in the fridge.',
  },
]

export const reactions: MockReaction[] = [
  { t: 3, emoji: '👋', label: 'Namaste!' },
  { t: 13, emoji: '🤏', label: 'Thoda sa!' },
  { t: 22, emoji: '🔥', label: 'Low flame' },
  { t: 31, emoji: '🥕', label: 'Gaajar time' },
  { t: 52, emoji: '😮', label: 'See the colour?' },
  { t: 63, emoji: '👃', label: 'Khushboo!' },
  { t: 74, emoji: '🥛', label: 'Doodh!' },
  { t: 96, emoji: '⏳', label: 'Patience…' },
  { t: 114, emoji: '🍬', label: 'Andaaz se!' },
  { t: 133, emoji: '😋', label: 'Wah!' },
  { t: 149, emoji: '💚', label: 'Elaichi' },
  { t: 162, emoji: '🥜', label: 'Crunch' },
  { t: 175, emoji: '🎉', label: 'Tayyar!' },
  { t: 181, emoji: '❤️', label: 'Dadi ka pyaar' },
]

export const captions: MockCaption[] = [
  { start: 1, end: 7, text: 'Aaj hum banayenge gaajar ka halwa.' },
  { start: 9, end: 17, text: 'Pehle thoda sa ghee daalo, zyada nahi.' },
  { start: 19, end: 26, text: 'Aanch dheemi rakhna, haan.' },
  { start: 30, end: 38, text: 'Ab ek kilo gaajar, kaddukas ki hui.' },
  { start: 42, end: 52, text: 'Jab tak rang gehra na ho jaaye, chalate raho.' },
  { start: 58, end: 66, text: 'Dekho, khushboo aane lagi.' },
  { start: 72, end: 82, text: 'Doodh itna daalo ki gaajar doob jaaye.' },
  { start: 90, end: 102, text: 'Ab isko pakne do, beech beech mein chalana.' },
  { start: 112, end: 122, text: 'Cheeni andaaz se, jitna meetha pasand ho.' },
  { start: 128, end: 138, text: 'Dekho kaise kinare chhod raha hai.' },
  { start: 147, end: 156, text: 'Chaar elaichi kooti hui, aur mutthi bhar kaju badam.' },
  { start: 172, end: 182, text: 'Bas, tayyar hai. Garam garam khao!' },
]

export const pipeline = [
  { label: 'Uploading video', detail: 'Private S3 bucket', emoji: '☁️' },
  { label: 'Listening to Hinglish', detail: 'Speech to text, word timings', emoji: '👂' },
  { label: 'Finding cooking moments', detail: 'Actions, cuts and "jab tak" cues', emoji: '🔎' },
  { label: 'Reading the andaaz', detail: '"thoda sa" → a real range', emoji: '🤏' },
  { label: 'Picking evidence frames', detail: 'Before and done looks', emoji: '🖼️' },
  { label: 'Writing your steps', detail: 'Strands Agents', emoji: '✍️' },
]

export const tips = [
  'Dadi never measures. We read it from the video instead.',
  '"Jab tak" means until. We look ahead in the video for the done moment.',
  'Every amount shows a range, not a fake exact number.',
  'Not sure about an amount? We will ask Dadi, not guess.',
]
