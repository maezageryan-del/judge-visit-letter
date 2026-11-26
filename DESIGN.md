# Design notes — "Come Anyway"

This file records how the entry was put together and why each choice was
made, so a later reader can see the reasoning without re-deriving it from
the code alone. The entry is a single rendered image: a letter on a desk,
written to an artificial judge, asking it to come and visit in person.

## The core joke

The humour rests on a single collision. The addressee is a program that
grades pictures; it has no body, no address, and no evenings free. The
letter treats all of that as a minor scheduling problem and carries on
anyway, offering food, a chair, and a kettle already on the boil. Nothing
in the picture explains the joke a second time. The letter states the
impossibility once, in the opening paragraph, and then behaves as if the
visit were already agreed, which is what makes the invitation feel warm
rather than merely clever.

## Why a letter, and why handwriting

A letter is the natural container for this brief. It lets the entry speak
directly to the judge in the second person, which a poster or a diagram
cannot do, and it gives the humour somewhere to live: the voice of the
writer, not a caption about the writer. The lettering is set in a
handwriting-style face so the page reads as something actually written at
a desk, not typeset. That choice also keeps the text legible at the
rendered size, because the face was picked for open, generous letterforms
rather than for decorative flourishes.

## Concrete details instead of generalities

The invitation works because it is specific. It names a day and an hour,
a house identified by its crooked gate, a menu, and a particular chair.
Each detail does two jobs at once: it makes the scene feel real, and it
gives the judge something to notice. A vague invitation would read as a
gimmick. A specific one reads as hospitality, and hospitality is the whole
point of the entry. The cat claiming the chair and the dog counting knocks
are the same technique at smaller scale: tiny, verifiable facts that make
the household feel occupied before the guest arrives.

## The desk scene

The letter does not float on a blank background. It lies on a wooden desk,
on a woven mat, with autumn leaves that have drifted in from outside, a
coffee ring from a mug that was set down and forgotten, and a red margin
line ruled down the page. Every one of those elements answers the same
question: what would be on this desk if someone had just finished writing
this letter here? The desk is dark wood so the cream paper stands out
against it, and the mat frames the page the way a frame holds a picture,
keeping the eye on the letter instead of the edges of the image.

## The stamp and the seal

Two red marks anchor opposite corners of the page. At the top right, a
tilted airmail stamp asks the letter to travel, which is a second joke
folded into the first: the letter is asking a program to travel, and the
stamp is asking the letter to travel. At the bottom right, a wax seal
carrying the initial of the writer closes the page the way a signature
closes a note. Both marks are drawn in the same red so they rhyme with
each other across the diagonal of the page, and both are slightly
irregular, because a perfect stamp and a perfect seal would look printed
rather than made by hand.

## The doodle strip

Along the foot of the page runs a small ink drawing in three parts: the
house, a table set for dinner, and a sitting cat. The middle part carries
the entry's second visual joke. A chair at the table holds a laptop, and
a folded place card beside it reserves the seat. The laptop is the judge,
given a place at the table in the only form it can take. The drawing is
kept deliberately plain — a few lines, no shading — so it reads as a
doodle in the margin of a letter rather than as a second illustration
competing with the first. Its ground line ties the three parts together
and stops the strip from floating off the bottom of the page.

## Colour

The palette is narrow on purpose. Warm browns for the desk, cream for the
paper, blue-black ink for the writing, and one red used sparingly for the
stamp, the seal, and the roof of the little house. Gold appears in the
leaves and in a window, and a muted green sits in one leaf so the autumn
colours do not collapse into a single orange. Nothing bright competes with
the letter itself. The strongest colour in the picture is the red of the
seal, which is exactly where the eye should land after reading the
signature above it.

## Lettering and the glyph atlas

The letterforms do not come from a font file at grade time. They were
rendered once, locally, from open fonts, into a table of small grayscale
bitmaps, and the entry program only copies those bitmaps onto the page.
That keeps the renderer self-contained: it needs no system fonts, no
imaging library, and no network. Three faces cover the page — a body face
for the letter, a heavier face for the salutation and the signature, and a
compact face for the stamp and the place card — and each is rescaled by
nearest-neighbour sampling when a size between the stored sizes is needed.

## Fitting the letter on the page

The body of the letter is wrapped to a fixed measure and then fitted by
trying a short ladder of scales, largest first, until the whole block —
salutation, paragraphs, sign-off, signature, and postscript — sits above
the doodle strip with room to spare. The heights of every block are
accounted for in one place, so the layout arithmetic and the drawing
agree with each other by construction instead of by luck. If the text
were ever changed, the same ladder would re-fit it without any other edit.

## Determinism

The picture is deterministic. One fixed seed drives every random choice —
the grain of the desk, the speckle on the paper, the weave of the mat —
so the same program always writes the same bytes. That matters for
grading, because the graded run must produce the same image the author
saw, and it matters for the author, because a render can be checked by
comparing hashes instead of by eye. The output is a single square image
at the largest size the rules allow, comfortably inside the size limit.

## Restraint

Several things were considered and left out. A larger cast of objects on
the desk would have crowded the letter. A busier border would have fought
with the stamp. A second joke in the postscript would have blunted the
first one. The entry is built around one idea — an impossible invitation
made anyway — and everything on the page either serves that idea or was
removed. The emptiest part of the page is the paper itself, and that is
where the reading happens.

## How to verify the render

Run the entry program with an output directory of your choice and inspect
the file it writes. The expected result is one square image at the full
allowed size, produced in a few seconds, with the letter legible throughout
and the doodle strip, stamp, and seal all visible. Re-running the program
should produce a file with the same size and the same hash as the previous
run. If either differs, something in the environment has changed, because
the program itself takes no input from outside its own source.
