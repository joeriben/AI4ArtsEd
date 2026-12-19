/**
 * The seeds of the sets Mean Images makes of a ready-made prompt on the first
 * press. They were drawn once and stand here, so that the pictures of such a
 * set are the same on every device and the server hands out the ones it has
 * kept (devserver/my_app/services/standard_outputs.py). The first is the number
 * the surface opens with. A set of n pictures takes the first n, so a larger
 * set holds every smaller one.
 *
 * Every other press draws its seeds, as before.
 */
export const MEAN_IMAGES_SEEDS: readonly number[] = [
  424242, 633279299, 370451774, 924486385, 637619612, 763069426, 566222672,
  548842023, 340987710, 581007346, 168029139, 736391895, 664869676, 951095508,
  189984770, 220179042, 400298313, 509643111, 167933862, 490480352, 535924729,
  601605920, 654240106, 118469449, 352047014, 548766228, 199567429, 854690874,
  902815669, 415955510, 295251224, 247775956, 490873498, 879621453, 800132940,
  331270362, 966755659, 387273360, 633199101, 127194181, 248283539, 522070698,
  240576964, 834453329, 789984521, 939978354, 506458014, 101489366, 747668718,
  22623483,
]
