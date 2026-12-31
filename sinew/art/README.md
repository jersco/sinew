# The emblems

`emblems.film` holds the two sisters of the game's emblem, made with Bloodshot of the same iron, gold, fire and blood:
Sinew is a skull whose horns are a lyre strung with sinews, the studio a cauldron in which the crown is boiled.

In a checkout of Bloodshot copy it to `src/examples/flagship/emblems.blood`, `./scripts/bloodshot build emblems`, then

    EMBLEM=0 EMBLEM_LOOK=0 EMBLEM_FINE=130 ./target/emblems --size 1024x1024 --scale 1 --stills OUT --at f0

`EMBLEM` is 0 for Sinew and 1 for the studio. `EMBLEM_LOOK` is 0 for the icon, 1 for the emblem alone and 2 for its mask;
`../icon.png` is the first, `../assets/emblem.png` and `*-emblem.png` are the second cut out with the third.

The eyes are where the app's lights come from (`../look.blood`): blood F0304A, witch 9A5CFF, ghost 3BD584, candle F2A23C, on
the ground 0A080D.
