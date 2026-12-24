# 0004: Image brick with our own camera loop

**Decision.** Read the USB camera ourselves and send each picture to App Lab's `arduino:object_detection` brick.

**Why.** The first version used the video brick. Arduino's source shows that it calls back only when something
is detected, so an empty bus and a dead camera look the same, and CabinGuard could never say "looks empty".
With the image brick every picture gets an answer, and we can measure brightness and AI time per picture.

**Cost.** Fewer pictures per second than the video brick. A parked bus does not need many.

**Also gained.** The laptop rehearsal uses the same loop, and a custom Edge Impulse model needs no code change.
