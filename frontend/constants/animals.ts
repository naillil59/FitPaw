export type Mood = "happy" | "normal" | "sad";
export type AnimalId = "chick"

export const ANIMALS: Record<AnimalId, Record<Mood, any>> = {
  chick: {
    happy: require("../assets/images/animals/chick-happy.png"),
    normal: require("../assets/images/animals/chick-normal.png"),
    sad: require("../assets/images/animals/chick-sad.png"),
  }
};