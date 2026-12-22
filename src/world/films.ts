// Which world belongs to which story, and every file each one needs. Metro only
// bundles files it can see named here.
export type Film = 'marlow' | 'tide' | 'pineglass'
export const filmFor: Record<string, Film> = {
  'the-last-showing': 'marlow',
  'wish-you-were-here': 'tide',
  'please-hold': 'pineglass',
}
export const worlds: Record<Film, number | string> = {
  marlow: require('../../assets/worlds/marlow.world'),
  tide: require('../../assets/worlds/tide.world'),
  pineglass: require('../../assets/worlds/pineglass.world'),
}
export const pictures: Record<string, number | string> = {
  film: require('../../assets/worlds/film.png'),
  postmark: require('../../assets/worlds/postmark.png'),
  lock: require('../../assets/worlds/lock.jpg'),
  back: require('../../assets/worlds/back.jpg'),
  titlecard: require('../../assets/worlds/titlecard.jpg'),
  dial: require('../../assets/worlds/dial.jpg'),
  vu: require('../../assets/worlds/vu.jpg'),
  house: require('../../assets/worlds/house.jpg'),
  card0: require('../../assets/worlds/card0.jpg'),
  card1: require('../../assets/worlds/card1.jpg'),
  card2: require('../../assets/worlds/card2.jpg'),
  card3: require('../../assets/worlds/card3.jpg'),
  card4: require('../../assets/worlds/card4.jpg'),
  card5: require('../../assets/worlds/card5.jpg'),
}
