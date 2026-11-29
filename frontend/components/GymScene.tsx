import { Image, View } from "react-native";
import { ANIMALS, AnimalId, Mood } from "../constants/animals";

const GYM_RATIO = 390 / 844; // gym.png width / height
const PET = { left: 0.275, bottom: 0.1422, width: 0.45, ratio: 1 }; // ratio = pet png width / height

type Props = { animal?: AnimalId; mood?: Mood };

export default function GymScene({ animal = "chick", mood = "normal" }: Props) {
  const petHeight = (PET.width * GYM_RATIO) / PET.ratio;

  return (
    <View
      pointerEvents="none"
      style={{ position: "absolute", bottom: 0, width: "100%", aspectRatio: GYM_RATIO }}
    >
      <Image
        source={require("../assets/images/gym.png")}
        resizeMode="stretch"
        style={{ width: "100%", height: "100%" }}
      />
      <Image
        source={ANIMALS[animal][mood]}
        resizeMode="contain"
        style={{
          position: "absolute",
          left: `${PET.left * 100}%`,
          bottom: `${PET.bottom * 100}%`,
          width: `${PET.width * 100}%`,
          height: `${petHeight * 100}%`,
        }}
      />
    </View>
  );
}