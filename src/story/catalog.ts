import type { Story } from '../model'
import { story } from './index'
import { tide } from './tide'
import { signal } from './signal'

type Access = { kind: 'included' } | { kind: 'purchase'; productId: string }
export type Listing = {
  episode: Story
  number: string
  genre: string
  minutes: string
  venue: string
  music: 'afterHours' | 'postmark' | 'carrier'
  artwork: string
  wallpaper: string
  frames: [string, string, string]
  title: [string, string]
  accent: string
  firstLead: string
  finalQuestion: string
  access: Access
}
export const premiere: Listing = {
  episode: story,
  number: '01',
  genre: 'Murder mystery',
  minutes: '25–40 min',
  venue: 'The Marlow',
  music: 'afterHours',
  artwork: 'marquee',
  wallpaper: 'booth',
  frames: ['curtain', 'house', 'kitchen'],
  title: ['The Last', 'Showing'],
  accent: '#E0F35A',
  firstLead: 'Start with Maya’s last six minutes. Pin two records and connect them on the evidence board.',
  finalQuestion: 'Who killed Maya?',
  access: { kind: 'included' },
}
export const seaside: Listing = {
  episode: tide,
  number: '02',
  genre: 'Relationship mystery',
  minutes: '10–15 min',
  venue: 'Paloma Motor Inn',
  music: 'postmark',
  artwork: 'tidePool',
  wallpaper: 'tideSea',
  frames: ['tidePool', 'tideKey', 'tideSea'],
  title: ['Wish You', 'Were Here'],
  accent: '#FFB28C',
  firstLead: 'Find out what Theo arranged behind the door that coral key opens.',
  finalQuestion: 'Who wrote the words on your Friday postcards?',
  access: { kind: 'included' },
}
export const radio: Listing = {
  episode: signal,
  number: '03',
  genre: 'Paranormal horror',
  minutes: '8–12 min',
  venue: 'Pineglass AM',
  music: 'carrier',
  artwork: 'signalTower',
  wallpaper: 'signalTower',
  frames: ['signalTower', 'signalTape', 'signalStudio'],
  title: ['Please', 'Hold'],
  accent: '#8FE5D7',
  firstLead: 'Listen for the moment the hold music changes. Pin two records that explain what you heard.',
  finalQuestion: 'Who put Nina on hold?',
  access: { kind: 'included' },
}
export const catalog: readonly Listing[] = [premiere, seaside, radio]
export const listingFor = (story: Story) => catalog.find((entry) => entry.episode.id === story.id) ?? premiere

// Store integration should provide verified, non-consumable entitlements.
// Save data and local preferences never grant access to purchased stories.
export function canPlay(listing: Listing, verifiedProducts: ReadonlySet<string>) {
  return listing.access.kind === 'included' || verifiedProducts.has(listing.access.productId)
}
