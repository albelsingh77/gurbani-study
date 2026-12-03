"""Small line drawings for the example cards, drawn by hand in a 120 x 80 box.

Each entry is (what a reader who cannot see it is told, the drawing). Lines take the
page's ink; class "a" is the saffron accent line, "f" a saffron fill, "s" a soft fill,
"b" the paper colour (to cover what is behind), "k" an ink fill. Parts with class "an"
move while the card is on screen; assets/site.css holds the movements, and every part
is drawn in its finished place so the picture is whole when nothing moves.
"""

WAVE = "c10-8 20-8 30 0s20 8 30 0 20-8 30 0 20 8 30 0 20-8 30 0 20 8 30 0 20-8 30 0 20 8 30 0"

PICS = {
    "ledger": ("A page of entries with one heading over them",
               '<rect x="32" y="8" width="56" height="66" rx="3"/>'
               '<path class="a an an-draw" pathLength="1" stroke-width="4" d="M40 21h40"/>'
               '<path d="M40 34h40M40 44h40M40 54h40M40 64h26"/>'),
    "speak": ("One person speaking to another",
              '<circle cx="26" cy="30" r="8"/><path d="M12 64c0-12 6-18 14-18s14 6 14 18"/>'
              '<circle cx="94" cy="30" r="8"/><path d="M80 64c0-12 6-18 14-18s14 6 14 18"/>'
              '<path class="a an an-march" stroke-dasharray="5 7" d="M40 30h32"/><path class="a" d="M70 24l7 6-7 6"/>'),
    "door": ("A door standing open",
             '<path d="M24 74h72"/><rect class="s" x="38" y="12" width="44" height="62" stroke="none"/><path d="M36 74V10h48v64"/>'
             '<g class="an an-swing"><path class="b" d="M38 12l28 8v50l-28 4z"/><circle class="k" cx="60" cy="46" r="2"/></g>'),
    "well": ("A well, with its bucket going down and coming up",
             '<path class="a" d="M24 74h72"/><path d="M40 74V50h40v24"/><path d="M44 50V18M76 50V18M40 18h40"/>'
             '<path class="an an-rope" d="M60 18v14"/><g class="an an-bucket"><path class="b" d="M54 32h12l-2 10h-8z"/></g>'),
    "ruled": ("A ruled line with letters written along it",
              '<rect x="14" y="14" width="92" height="54" rx="3"/><path class="a" stroke-width="2.5" d="M22 34h76"/>'
              '<path class="an an-seq" style="--i:0" d="M30 34v14M26 48h8"/>'
              '<path class="an an-seq" style="--i:1" d="M44 34v8c0 6 8 6 8 0v-8"/>'
              '<path class="an an-seq" style="--i:2" d="M62 34v14M62 41h8v7"/>'
              '<path class="an an-seq" style="--i:3" d="M82 34c8 2 8 12 0 14"/>'),
    "sail": ("A boat whose sail fills with the wind",
             '<path d="M34 60h52l-8 12H42z"/><path d="M60 60V14"/>'
             '<path class="a an an-puff" d="M61 16c16 8 22 22 22 38H61z"/>'
             '<path class="an an-march" stroke-dasharray="6 6" d="M8 22h30M4 36h26M10 50h18"/>'),
    "bag": ("A bag and the three things put in it",
            '<path d="M34 28h52l6 44H28z"/><path d="M48 28c0-14 24-14 24 0"/>'
            '<circle class="f an an-seq" style="--i:0" cx="48" cy="50" r="5"/>'
            '<circle class="f an an-seq" style="--i:1" cx="62" cy="57" r="5"/>'
            '<circle class="f an an-seq" style="--i:2" cx="74" cy="48" r="5"/>'),
    "sprout": ("A seed in the ground and the plant growing from it",
               '<path d="M14 58h92"/><ellipse class="k" cx="60" cy="66" rx="5" ry="3.5"/>'
               '<path class="a an an-draw" pathLength="1" d="M60 62V24"/>'
               '<path class="a an an-leaf" style="transform-origin:100% 100%" d="M60 42c-12 0-16-8-16-14 10 0 16 6 16 14z"/>'
               '<path class="a an an-leaf" style="--i:1;transform-origin:0 100%" d="M60 32c12 0 16-8 16-14-10 0-16 6-16 14z"/>'),
    "lamp": ("A lamp and the circle of light around it",
             '<circle class="s an an-pulse" cx="60" cy="40" r="30" stroke="none"/>'
             '<path class="b" d="M40 54h40c0 8-8 14-20 14s-20-6-20-14z"/>'
             '<path class="f an an-flick" style="transform-origin:50% 100%" d="M60 50c-5-6-2-12 0-18 2 6 5 12 0 18z"/>'),
    "potter": ("A potter at the wheel, with finished pots beside it",
               '<ellipse cx="38" cy="64" rx="24" ry="6"/><path class="an an-march" stroke-dasharray="5 7" d="M16 66a22 5 0 0 0 44 0"/>'
               '<path class="b" d="M28 60c-6-10 2-16 4-22h12c2 6 10 12 4 22z"/>'
               '<path class="a an an-seq" style="--i:0" d="M76 70c-4-7 1-11 3-15h8c2 4 7 8 3 15z"/>'
               '<path class="a an an-seq" style="--i:1" d="M96 70c-4-7 1-11 3-15h8c2 4 7 8 3 15z"/>'
               '<path class="a an an-seq" style="--i:2" d="M86 48c-4-7 1-11 3-15h8c2 4 7 8 3 15z"/>'),
    "doors": ("A row of five doors",
              '<path d="M6 66h108"/>' + "".join(
                  f'<rect class="s an an-seq" style="--i:{i}" x="{12 + 21 * i}" y="30" width="14" height="36"/>' for i in range(5))),
    "pot": ("A cooked pot with steam rising, and a spoon",
            '<path d="M32 42h56v16c0 8-8 14-28 14s-28-6-28-14z"/><path d="M26 42h68"/>'
            '<path class="a an an-rise" d="M48 34c-4-5 4-7 0-12"/><path class="a an an-rise" style="--i:1" d="M60 34c-4-5 4-7 0-12"/>'
            '<path class="a an an-rise" style="--i:2" d="M72 34c-4-5 4-7 0-12"/>'
            '<path d="M106 12L94 36"/><ellipse class="b" cx="92" cy="40" rx="4" ry="5" transform="rotate(27 92 40)"/>'),
    "refrain": ("Four verses, each closed by the same short line",
                '<path d="M14 12h36M14 20h28M68 12h30M68 20h38M14 46h40M14 54h24M68 46h26M68 54h36"/>'
                '<path class="a an an-seq" stroke-width="3.5" style="--i:0" d="M14 30h30"/>'
                '<path class="a an an-seq" stroke-width="3.5" style="--i:1" d="M68 30h30"/>'
                '<path class="a an an-seq" stroke-width="3.5" style="--i:2" d="M14 64h30"/>'
                '<path class="a an an-seq" stroke-width="3.5" style="--i:3" d="M68 64h30"/>'),
    "letters": ("Three letters all sent to the same one",
                "".join(f'<rect x="10" y="{y}" width="26" height="16" rx="2"/><path d="M10 {y + 1}l13 8 13-8"/>' for y in (8, 32, 56)) +
                '<path class="a an an-march" stroke-dasharray="5 7" d="M40 16l50 20M40 40h50M40 64l50-20"/>'
                '<circle class="f" cx="102" cy="40" r="8"/>'),
    "sun": ("The sun, with clouds passing in front of it",
            '<circle class="f" cx="60" cy="38" r="14"/>'
            '<path class="a" d="M60 12v6M60 58v6M34 38h6M80 38h6M42 20l4 4M74 52l4 4M78 20l-4 4M46 52l-4 4"/>'
            '<path class="b an an-drift" d="M22 62c-8 0-8-11 0-11 1-8 14-8 15 0 8 0 8 11 0 11z"/>'
            '<path class="b an an-drift" style="--i:1" d="M80 32c-7 0-7-10 0-10 1-7 13-7 14 0 7 0 7 10 0 10z"/>'),
    "branch": ("One stem dividing into three branches",
               '<path d="M60 74V52"/><circle class="k" cx="60" cy="74" r="3"/>'
               '<path class="a an an-seq" style="--i:0" d="M60 52C60 40 30 42 26 28"/>'
               '<path class="a an an-seq" style="--i:1" d="M60 52V26"/>'
               '<path class="a an an-seq" style="--i:2" d="M60 52c0-12 30-10 34-24"/>'
               '<rect class="s" x="14" y="10" width="24" height="16" rx="3"/><rect class="s" x="48" y="8" width="24" height="16" rx="3"/>'
               '<rect class="s" x="82" y="10" width="24" height="16" rx="3"/>'),
    "bricks": ("A wall going up, one brick at a time",
               '<path d="M12 72h96"/><rect x="22" y="58" width="24" height="12"/><rect x="48" y="58" width="24" height="12"/>'
               '<rect x="74" y="58" width="24" height="12"/><rect x="35" y="44" width="24" height="12"/><rect x="61" y="44" width="24" height="12"/>'
               '<rect class="s an an-drop" x="48" y="30" width="24" height="12"/>'),
    "scale": ("A written page beside a pair of scales",
              '<rect x="10" y="22" width="34" height="44" rx="2"/><path class="a an an-draw" pathLength="1" d="M16 32h22M16 40h22M16 48h14"/>'
              '<path d="M84 70V28M70 70h28"/>'
              '<g class="an an-tilt" style="transform-origin:50% 0"><path d="M62 28h44"/><path class="b" d="M62 28l-7 16h14zM106 28l-7 16h14z"/></g>'),
    "root": ("One root with three different shoots",
             '<path d="M10 52h100"/><path class="a" d="M60 52v22M60 60c-8 2-14 6-18 12M60 60c8 2 14 6 18 12"/>'
             '<path d="M60 52C60 40 40 40 36 30M60 52V24M60 52c0-12 20-12 24-22"/>'
             '<circle class="s an an-seq" style="--i:0" cx="36" cy="22" r="7"/>'
             '<rect class="s an an-seq" style="--i:1" x="53" y="8" width="14" height="14" rx="2"/>'
             '<path class="s an an-seq" style="--i:2" d="M84 12l8 16H76z"/>'),
    "stores": ("Sacks in a store, and a ladle serving from them",
               '<path d="M14 72h92"/>'
               '<path d="M22 72c-6-14-4-26 4-30h12c8 4 10 16 4 30z"/><path d="M26 42c2-4 10-4 12 0"/>'
               '<path d="M52 72c-6-14-4-26 4-30h12c8 4 10 16 4 30z"/><path d="M56 42c2-4 10-4 12 0"/>'
               '<g class="an an-bob"><path class="a" d="M104 18L92 44"/><path class="f" d="M82 44h18c0 6-4 10-9 10s-9-4-9-10z"/></g>'),
    "beads": ("Different beads on one thread",
              '<path class="a an an-march" stroke-dasharray="5 7" d="M6 40h108"/>'
              '<circle class="b" cx="24" cy="40" r="9"/><rect class="b" x="43" y="31" width="18" height="18" rx="2"/>'
              '<path class="b" d="M82 28l11 12-11 12-11-12z"/><circle class="b" cx="106" cy="40" r="7"/>'),
    "wave": ("A drop of water falling into water",
             f'<path class="a an an-wave" d="M-20 56{WAVE}"/><path class="a an an-wave" style="--i:1" d="M-50 68{WAVE}"/>'
             '<path class="f an an-fall" d="M60 12c-5 8-7 11-7 15a7 7 0 0 0 14 0c0-4-2-7-7-15z"/>'),
    "watch": ("The sea moving, and an eye above it",
              '<path d="M36 26c14-14 34-14 48 0-14 14-34 14-48 0z"/><circle class="k an an-look" cx="60" cy="26" r="5"/>'
              f'<path class="a an an-wave" d="M-20 58{WAVE}"/><path class="a an an-wave" style="--i:1" d="M-50 70{WAVE}"/>'),
    "clock": ("A clock face with no fixed hands",
              '<circle cx="60" cy="40" r="28"/><path d="M60 15v5M60 60v5M35 40h5M80 40h5M42 22l3 3M75 55l3 3M78 22l-3 3M45 55l-3 3"/>'
              '<circle class="k" cx="60" cy="40" r="2.5"/>'
              '<path class="a an an-spin" style="transform-origin:50% 100%" stroke-dasharray="3 5" d="M60 40V20"/>'),
    "pen": ("A pen writing a line across a page",
            '<rect x="12" y="12" width="96" height="58" rx="3"/>'
            '<path class="a an an-draw" pathLength="1" stroke-width="2.5" d="M22 54c7-12 12 6 20-4s12 8 20-2 8 2 12 0"/>'
            '<g class="an an-bob"><path class="b" d="M78 46l16-28 8 5-16 28z"/><path class="k" d="M78 46l-2 9 10-4z"/></g>'),
    "stroke": ("A straight stroke drawn beside a shaky one",
               '<rect x="12" y="10" width="96" height="60" rx="3"/><path d="M22 60h76" opacity=".4"/>'
               '<path d="M34 60c5-9-3-12 3-19s-2-11 5-19"/>'
               '<path class="a an an-draw" pathLength="1" stroke-width="3" d="M70 60l18-38"/>'),
    "string": ("A plucked string, with its sound going out",
               '<path d="M16 62V34M104 62V34M10 62h100"/>'
               '<path class="a an an-flick" stroke-width="2.5" d="M16 42c30-10 58 10 88 0"/>'
               '<path class="an an-rise" style="--i:0" d="M44 26c4-5 12-5 16 0"/>'
               '<path class="an an-rise" style="--i:1" d="M60 17c4-5 12-5 16 0"/>'
               '<path class="an an-rise" style="--i:2" d="M36 12c4-5 12-5 16 0"/>'),
    "tune": ("Evenly spaced beats, and a line of melody rising and falling over them",
             '<path d="M12 64h96M22 64v-7M38 64v-7M54 64v-7M70 64v-7M86 64v-7M102 64v-7"/>'
             '<path class="a an an-draw" pathLength="1" stroke-width="2.5" d="M22 42c6-22 10-22 16 0s10 12 16-6 10-14 16 2 10 10 16-4 10-8 16 2"/>'),
    "gift": ("A parcel tied with ribbon, beside a bill with its lines of charges",
             '<rect x="14" y="36" width="42" height="34" rx="2"/><path d="M14 47h42"/><path class="a" stroke-width="2.5" d="M35 36v34"/>'
             '<path class="a an an-tilt" d="M35 36c-12-14-20-2-11 0zM35 36c12-14 20-2 11 0z"/>'
             '<rect x="72" y="18" width="34" height="52" rx="2"/><path d="M78 29h22M78 38h22M78 47h22"/>'
             '<path class="an an-seq" stroke-width="2.5" d="M78 60h22"/>'),
    "ring": ("One circle, with points inside it at different distances from the middle",
             '<circle cx="60" cy="40" r="33"/><circle class="f an an-pulse" cx="60" cy="40" r="5"/>'
             '<circle class="k" cx="71" cy="33" r="2.5"/><circle class="k" cx="45" cy="49" r="2.5"/><circle class="k" cx="78" cy="58" r="2.5"/>'
             '<circle class="k" cx="40" cy="25" r="2.5"/><circle class="k" cx="85" cy="29" r="2.5"/>'
             '<path class="a an an-march" stroke-dasharray="5 7" d="M60 40l25-11"/>'),
    "glasses": ("A pair of glasses being worn, the eyes looking from side to side",
                '<circle cx="42" cy="40" r="15"/><circle cx="78" cy="40" r="15"/><path d="M57 38c2-3 4-3 6 0M27 36L12 28M93 36l15-8"/>'
                '<circle class="k an an-look" cx="42" cy="41" r="3.5"/><circle class="k an an-look" cx="78" cy="41" r="3.5"/>'),
    "mirror": ("A round mirror catching a beam of light and sending it on",
               '<circle cx="76" cy="38" r="21"/><path d="M76 59v12M62 71h28"/>'
               '<circle class="f an an-pulse" cx="16" cy="14" r="6"/>'
               '<path class="a an an-march" stroke-dasharray="5 7" d="M22 18l42 16"/>'
               '<path class="a an an-march" stroke-dasharray="5 7" d="M64 34L22 64"/>'),
    "basin": ("Water falling into a basin, beside a page with one word crossed",
              '<path d="M10 48h48c0 13-9 22-24 22S10 61 10 48z"/>'
              '<path class="a an an-fall" d="M34 10v6"/><path class="a an an-fall" style="animation-delay:.8s" d="M25 14v6"/>'
              '<path class="a an an-fall" style="animation-delay:1.6s" d="M43 14v6"/>'
              '<rect x="72" y="14" width="36" height="56" rx="2"/><path d="M78 26h24M78 36h24M78 60h16"/>'
              '<path class="a" stroke-width="2.5" d="M79 44l8 8M87 44l-8 8"/>'),
    "key": ("A key beside two locks; it is cut for one of them",
            '<circle cx="24" cy="40" r="10"/><path d="M34 40h30M54 40v8M62 40v6"/>'
            '<rect x="80" y="10" width="26" height="24" rx="3"/><circle class="f an an-pulse" cx="93" cy="19" r="3.5"/><path class="a" d="M93 22v6"/>'
            '<rect x="80" y="46" width="26" height="24" rx="3"/><circle class="k" cx="93" cy="55" r="3"/><path d="M93 58v6"/>'
            '<path class="a an an-march" stroke-dasharray="5 7" d="M66 36l12-12"/>'),
    "dye": ("A cloth going down into a vat of dye and taking the colour",
            '<path class="f" d="M31 52h58l-4 20H35z"/><path d="M26 48h68l-6 26H32z"/><path d="M38 8h44"/>'
            '<g class="an an-bucket"><path class="b" d="M48 8h24v32H48z"/><path class="f" d="M48 26h24v14H48z"/><path d="M48 8v32h24V8"/></g>'),
    "anvil": ("A hammer over an anvil, with sparks",
              '<path d="M36 50h50v8H74l5 14H43l5-14H36z"/><path d="M36 50c-10 0-17 2-22 6 7 0 15 0 22 2"/>'
              '<g class="an an-tilt" style="transform-origin:100% 100%"><path d="M100 44L78 24"/><path class="b" d="M66 22l10-10 10 10-10 10z"/></g>'
              '<path class="a an an-seq" style="--i:0" d="M58 44l-5-9"/><path class="a an an-seq" style="--i:1" d="M66 42v-9"/>'
              '<path class="a an an-seq" style="--i:2" d="M50 46l-9-5"/>'),
    "swim": ("A swimmer's head and arm above the moving sea",
             '<circle class="f an an-bob" cx="60" cy="34" r="6"/><path class="an an-bob" d="M68 40c6-8 14-8 18-2"/>'
             f'<path class="a an an-wave" d="M-20 50{WAVE}"/><path class="a an an-wave" style="--i:1" d="M-50 64{WAVE}"/>'),
    "sum": ("A slate with a sum in strokes: two and two, with five strokes written as the answer and crossed",
            '<rect x="16" y="10" width="88" height="60" rx="4"/>'
            '<path d="M27 26v16M32 26v16M39 34h8M43 30v8M54 26v16M59 26v16M66 31h8M66 37h8"/>'
            + "".join(f'<path class="a an an-seq" style="--i:{i}" d="M{80 + 4 * i} 26v16"/>' for i in range(5)) +
            '<path class="a" stroke-width="2.5" d="M83 50l10 10M93 50l-10 10"/>'),
    "sign": ("A warning sign standing at the edge of the road it warns about",
             '<path d="M6 48h108M6 70h108"/><path class="an an-march" stroke-dasharray="6 6" d="M8 59h104"/>'
             '<path d="M84 48V32"/><path class="b" d="M84 6l15 26H69z"/>'
             '<path class="a" stroke-width="2.5" d="M84 15v8"/><circle class="f an an-pulse" cx="84" cy="27" r="2"/>'),
    "train": ("One railway carriage with two passengers at its windows: one asleep, one awake and looking out",
              '<rect x="12" y="18" width="96" height="40" rx="6"/>'
              '<rect class="s" x="22" y="26" width="30" height="20" rx="2"/><rect class="s" x="68" y="26" width="30" height="20" rx="2"/>'
              '<circle class="b" cx="35" cy="39" r="5.5"/><path d="M32 40h6"/>'
              '<path class="an an-rise" d="M43 31h4l-4 4h4"/>'
              '<circle class="b" cx="83" cy="38" r="5.5"/><circle class="k an an-look" cx="84" cy="37" r="1.7"/>'
              '<circle class="b" cx="32" cy="62" r="6"/><circle class="b" cx="88" cy="62" r="6"/>'
              '<path class="a an an-march" stroke-dasharray="6 6" d="M4 72h112"/>'),
    "pin": ("A folded map with a marker dropped on one spot",
            '<path d="M14 20l30-8 32 8 30-8v50l-30 8-32-8-30 8z"/><path d="M44 12v50M76 20v50" opacity=".4"/>'
            '<ellipse class="a" cx="60" cy="52" rx="7" ry="2.5"/>'
            '<g class="an an-drop"><path class="f" d="M60 50c-8-10-11-14-11-19a11 11 0 0 1 22 0c0 5-3 9-11 19z"/>'
            '<circle class="b" cx="60" cy="31" r="4" stroke="none"/></g>'),
}
