# Surface references

These fixed grayscale crops are test inputs. The stack generator never writes them.

* Frames 0, 12, 24 and 38 come from the original 2048 × 858 Drift renders. Unreal uses out/final_frames with zero-based numbering. Blender uses out/frames with one-based numbering. The crops use OpenCV area resize to 1138 × 476 and grayscale rows 128–469, columns 29–1108. These align with rows 210–551 of a finished panel.
* Frame 70 is a supplementary spray sample from the new dive camera. The matched Drift camera does not follow that path. Resize the native 2304 × 1296 render to 1138 × 640 and use rows 110–319, columns 29–628. The fleck count samples the sky directly above the breaking crest.

The checks measure image structure, local contrast, fine detail and brightness at the same ridges. They are proxies for visible foam and spray. They cannot identify material parameters from pixels or judge whether a different composition looks good. Review the movie as well as the scores.
