# Demo script

## Live demo, 90 seconds

| Say | Do | They see |
|---|---|---|
| "The trip is over. The driver presses one button." | Press End trip, seats empty | Blue lights, then LOOKS EMPTY |
| "It still asks a person to walk the bus." | Point at the PIN box | The trip cannot close by itself |
| "Now one child is asleep in the back." | A teammate or the doll goes in seat 3B, press again | Red lights, beeps, 3B turns red |
| "Even a forgotten bag matters. A bag can hide a child." | Backpack on 2A, press again | Amber, "backpack" on 2A |
| "Now try to fool it." | Hand over the challenge card, the judge covers the camera | NOT SURE, with the reason |
| "And if the computer crashes?" | Press Stop in App Lab | Purple lights by themselves |

Point at "What the AI sees": outlines only, so no child's face is ever shown or saved.

## Video, about 1 min 40 s

Film the real prototype sideways, in one take per line. The event asks for a video of the prototype working in real time.

| Time | Picture | Voice |
|---|---|---|
| 0:00-0:12 | A parked bus (own footage, or a Blender film if we make one) | "A school bus is parked. The driver has gone. One child is still asleep inside." |
| 0:12-0:22 | Team member with a Skooly watch | "Skooly already knows who got on the bus. CabinGuard checks that nobody is left on it." |
| 0:22-0:50 | Real table: End trip, empty, then doll in 3B | "One button. A camera and an AI model run on the Arduino itself, with no internet." |
| 0:50-1:05 | Backpack on 2A | "It notices a forgotten bag too, because a bag can hide a child." |
| 1:05-1:20 | Hand over the lens, then Stop in App Lab | "If it cannot see, it says so. If it crashes, the second chip raises the alarm." |
| 1:20-1:30 | PIN, trip closes | "A person always has the last word." |
| 1:30-1:40 | Measured numbers from our own checks, logo | "Skooly CabinGuard. Nobody left behind." |

## If something fails

- Board or Wi-Fi: run the rehearsal on the laptop (`rehearsal/run.py`) and say clearly that it is the laptop version.
- Everything: play the video.
