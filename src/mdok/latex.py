import re
from typing import Dict

from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock
from markdown_it.rules_inline import StateInline

# LaTeX command -> Unicode mapping
LATEX_SYMBOLS: Dict[str, str] = {
    # Arrows
    r"\leftrightarrow": "↔",
    r"\longleftrightarrow": "⟷",
    r"\Leftrightarrow": "⇔",
    r"\Longleftrightarrow": "⟺",
    r"\iff": "⟺",
    r"\rightarrow": "→",
    r"\to": "→",
    r"\longrightarrow": "⟶",
    r"\Rightarrow": "⇒",
    r"\Longrightarrow": "⟹",
    r"\implies": "⟹",
    r"\leftarrow": "←",
    r"\gets": "←",
    r"\longleftarrow": "⟵",
    r"\Leftarrow": "⇐",
    r"\Longleftarrow": "⟸",
    r"\impliedby": "⟸",
    r"\uparrow": "↑",
    r"\Uparrow": "⇑",
    r"\downarrow": "↓",
    r"\Downarrow": "⇓",
    r"\updownarrow": "↕",
    r"\Updownarrow": "⇕",
    r"\mapsto": "↦",
    r"\longmapsto": "⟼",
    r"\mapsfrom": "↤",
    r"\longmapsfrom": "⟻",
    r"\Mapsto": "⤇",
    r"\Mapsfrom": "⤆",
    r"\hookrightarrow": "↪",
    r"\hookleftarrow": "↩",
    r"\nearrow": "↗",
    r"\searrow": "↘",
    r"\swarrow": "↙",
    r"\nwarrow": "↖",
    r"\leftharpoonup": "↼",
    r"\rightharpoonup": "⇀",
    r"\leftharpoondown": "↽",
    r"\rightharpoondown": "⇁",
    r"\upharpoonleft": "↿",
    r"\upharpoonright": "↾",
    r"\downharpoonleft": "⇃",
    r"\downharpoonright": "⇂",
    r"\rightleftharpoons": "⇌",
    r"\leftrightharpoons": "⇋",
    r"\twoheadrightarrow": "↠",
    r"\twoheadleftarrow": "↞",
    r"\leftarrowtail": "↢",
    r"\rightarrowtail": "↣",
    r"\looparrowleft": "↫",
    r"\looparrowright": "↬",
    r"\curvearrowleft": "↶",
    r"\curvearrowright": "↷",
    r"\circlearrowleft": "↺",
    r"\circlearrowright": "↻",
    r"\Lsh": "↰",
    r"\Rsh": "↱",
    r"\rightrightarrows": "⇉",
    r"\leftleftarrows": "⇇",
    r"\upuparrows": "⇈",
    r"\downdownarrows": "⇊",
    r"\leftrightarrows": "⇆",
    r"\rightleftarrows": "⇄",
    r"\multimap": "⊸",
    r"\leadsto": "↝",
    r"\rightsquigarrow": "⇝",
    r"\leftrightsquigarrow": "↭",
    r"\dashrightarrow": "⇢",
    r"\dashleftarrow": "⇠",
    r"\nleftarrow": "↚",
    r"\nrightarrow": "↛",
    r"\nleftrightarrow": "↮",
    r"\nLeftarrow": "⇍",
    r"\nRightarrow": "⇏",
    r"\nLeftrightarrow": "⇎",
    # Relations & Comparisons
    r"\not\equiv": "≢",
    r"\not\in": "∉",
    r"\not\ni": "∌",
    r"\not\subset": "⊄",
    r"\not\supset": "⊅",
    r"\not\subseteq": "⊈",
    r"\not\supseteq": "⊉",
    r"\not\sim": "≁",
    r"\not\simeq": "≄",
    r"\not\approx": "≉",
    r"\not\cong": "≇",
    r"\not\le": "≰",
    r"\not\leq": "≰",
    r"\not\ge": "≱",
    r"\not\geq": "≱",
    r"\not\prec": "⊀",
    r"\not\succ": "⊁",
    r"\not\preceq": "⋠",
    r"\not\succeq": "⋡",
    r"\not\parallel": "∦",
    r"\not\mid": "∤",
    r"\not\models": "⊭",
    r"\not\vdash": "⊬",
    r"\not\exists": "∄",
    r"\not=": "≠",
    r"\le": "≤",
    r"\leq": "≤",
    r"\leqslant": "⩽",
    r"\ge": "≥",
    r"\geq": "≥",
    r"\geqslant": "⩾",
    r"\neq": "≠",
    r"\ne": "≠",
    r"\approx": "≈",
    r"\thickapprox": "≈",
    r"\approxeq": "≊",
    r"\cong": "≅",
    r"\equiv": "≡",
    r"\sim": "∼",
    r"\thicksim": "∼",
    r"\backsim": "∽",
    r"\simeq": "≃",
    r"\backsimeq": "⋍",
    r"\asymp": "≍",
    r"\propto": "∝",
    r"\varpropto": "∝",
    r"\ll": "≪",
    r"\gg": "≫",
    r"\lll": "⋘",
    r"\ggg": "⋙",
    r"\lessdot": "⋖",
    r"\gtrdot": "⋗",
    r"\lesssim": "≲",
    r"\gtrsim": "≳",
    r"\lessapprox": "⪅",
    r"\gtrapprox": "⪆",
    r"\lessgtr": "≶",
    r"\gtrless": "≷",
    r"\lesseqgtr": "⋚",
    r"\gtreqless": "⋛",
    r"\prec": "≺",
    r"\succ": "≻",
    r"\preceq": "≼",
    r"\succeq": "≽",
    r"\preccurlyeq": "≼",
    r"\succcurlyeq": "≽",
    r"\curlyeqprec": "⋞",
    r"\curlyeqsucc": "⋟",
    r"\precsim": "≾",
    r"\succsim": "≿",
    r"\precneqq": "⪵",
    r"\succneqq": "⪶",
    r"\perp": "⊥",
    r"\parallel": "∥",
    r"\nparallel": "∦",
    r"\mid": "∣",
    r"\nmid": "∤",
    r"\models": "⊨",
    r"\vDash": "⊨",
    r"\Vdash": "⊩",
    r"\Vvdash": "⊪",
    r"\vdash": "⊢",
    r"\dashv": "⊣",
    r"\nvdash": "⊬",
    r"\nvDash": "⊭",
    r"\nVdash": "⊮",
    r"\nVDash": "⊯",
    r"\bowtie": "⋈",
    r"\ltimes": "⋉",
    r"\rtimes": "⋊",
    r"\leftthreetimes": "⋋",
    r"\rightthreetimes": "⋌",
    r"\triangleq": "≜",
    r"\circeq": "≗",
    r"\doteq": "≐",
    r"\doteqdot": "≑",
    r"\fallingdotseq": "≒",
    r"\risingdotseq": "≓",
    r"\eqcirc": "≖",
    r"\bumpeq": "≏",
    r"\Bumpeq": "≎",
    r"\coloneqq": "≔",
    r"\coloneq": "≔",
    r"\eqqcolon": "≕",
    r"\eqcolon": "≕",
    r"\defeq": "≝",
    # Sets & Logic
    r"\in": "∈",
    r"\notin": "∉",
    r"\ni": "∋",
    r"\owns": "∋",
    r"\notni": "∌",
    r"\subset": "⊂",
    r"\subseteq": "⊆",
    r"\nsubset": "⊄",
    r"\nsubseteq": "⊈",
    r"\subsetneq": "⊊",
    r"\varsubsetneq": "⊊",
    r"\supset": "⊃",
    r"\supseteq": "⊇",
    r"\nsupset": "⊅",
    r"\nsupseteq": "⊉",
    r"\supsetneq": "⊋",
    r"\varsupsetneq": "⊋",
    r"\Subset": "⋐",
    r"\Supset": "⋑",
    r"\sqsubset": "⊏",
    r"\sqsupset": "⊐",
    r"\sqsubseteq": "⊑",
    r"\sqsupseteq": "⊒",
    r"\cup": "∪",
    r"\cap": "∩",
    r"\Cup": "⋓",
    r"\Cap": "⋒",
    r"\bigcup": "⋃",
    r"\bigcap": "⋂",
    r"\uplus": "⊎",
    r"\biguplus": "⨄",
    r"\sqcup": "⊔",
    r"\bigsqcup": "⨆",
    r"\sqcap": "⊓",
    r"\bigsqcap": "⨅",
    r"\cupdot": "⊍",
    r"\setminus": "∖",
    r"\smallsetminus": "∖",
    r"\complement": "∁",
    r"\emptyset": "∅",
    r"\varnothing": "∅",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\nexists": "∄",
    r"\neg": "¬",
    r"\lnot": "¬",
    r"\land": "∧",
    r"\wedge": "∧",
    r"\bigwedge": "⋀",
    r"\lor": "∨",
    r"\vee": "∨",
    r"\bigvee": "⋁",
    r"\barwedge": "⊼",
    r"\veebar": "⊻",
    r"\doublebarwedge": "⌆",
    r"\oplus": "⊕",
    r"\bigoplus": "⨁",
    r"\otimes": "⊗",
    r"\bigotimes": "⨂",
    r"\ominus": "⊖",
    r"\odot": "⊙",
    r"\bigodot": "⨀",
    r"\oslash": "⊘",
    r"\circledast": "⊛",
    r"\circledcirc": "⊚",
    r"\circleddash": "⊝",
    r"\boxplus": "⊞",
    r"\boxminus": "⊟",
    r"\boxtimes": "⊠",
    r"\boxdot": "⊡",
    r"\intercal": "⊺",
    r"\amalg": "⨿",
    r"\top": "⊤",
    r"\bot": "⊥",
    r"\therefore": "∴",
    r"\because": "∵",
    # Binary operators & Calculus
    r"\times": "×",
    r"\div": "÷",
    r"\divideontimes": "⋇",
    r"\pm": "±",
    r"\mp": "∓",
    r"\cdot": "·",
    r"\centerdot": "·",
    r"\ast": "∗",
    r"\star": "⋆",
    r"\circ": "∘",
    r"\bullet": "•",
    r"\diamond": "⋄",
    r"\wr": "≀",
    r"\infty": "∞",
    r"\partial": "∂",
    r"\nabla": "∇",
    r"\int": "∫",
    r"\iint": "∬",
    r"\iiint": "∭",
    r"\iiiint": "⨌",
    r"\idotsint": "∫⋯∫",
    r"\oint": "∮",
    r"\oiint": "∯",
    r"\oiiint": "∰",
    r"\sum": "∑",
    r"\prod": "∏",
    r"\coprod": "∐",
    r"\sqrt": "√",
    r"\surd": "√",
    r"\prime": "′",
    r"\backprime": "‵",
    r"\dots": "…",
    r"\ldots": "…",
    r"\cdots": "⋯",
    r"\vdots": "⋮",
    r"\ddots": "⋱",
    # Delimiters & Geometry
    r"\langle": "⟨",
    r"\rangle": "⟩",
    r"\lceil": "⌈",
    r"\rceil": "⌉",
    r"\lfloor": "⌊",
    r"\rfloor": "⌋",
    r"\ulcorner": "⌜",
    r"\urcorner": "⌝",
    r"\llcorner": "⌞",
    r"\lrcorner": "⌟",
    r"\llbracket": "⟦",
    r"\rrbracket": "⟧",
    r"\lVert": "‖",
    r"\rVert": "‖",
    r"\Vert": "‖",
    r"\lvert": "|",
    r"\rvert": "|",
    r"\vert": "|",
    r"\{": "{",
    r"\}": "}",
    r"\|": "‖",
    r"\backslash": "\\",
    r"\slash": "/",
    r"\%": "%",
    r"\_": "_",
    r"\&": "&",
    r"\#": "#",
    r"\$": "$",
    r"\angle": "∠",
    r"\measuredangle": "∡",
    r"\sphericalangle": "∢",
    r"\triangle": "△",
    r"\bigtriangleup": "△",
    r"\bigtriangledown": "▽",
    r"\triangledown": "▽",
    r"\triangleleft": "◁",
    r"\triangleright": "▷",
    r"\blacktriangle": "▲",
    r"\blacktriangledown": "▼",
    r"\blacktriangleleft": "◀",
    r"\blacktriangleright": "▶",
    r"\Box": "□",
    r"\square": "□",
    r"\blacksquare": "■",
    r"\lozenge": "◊",
    r"\blacklozenge": "⧫",
    r"\bigcirc": "◯",
    r"\checkmark": "✓",
    r"\dagger": "†",
    r"\ddagger": "‡",
    r"\ell": "ℓ",
    r"\hbar": "ℏ",
    r"\hslash": "ℏ",
    r"\imath": "ı",
    r"\jmath": "ȷ",
    r"\Re": "ℜ",
    r"\Im": "ℑ",
    r"\wp": "℘",
    r"\weierp": "℘",
    r"\aleph": "ℵ",
    r"\beth": "ℶ",
    r"\gimel": "ℷ",
    r"\daleth": "ℸ",
    r"\eth": "ð",
    r"\mho": "℧",
    r"\Finv": "Ⅎ",
    r"\Game": "⅁",
    r"\degree": "°",
    r"\flat": "♭",
    r"\natural": "♮",
    r"\sharp": "♯",
    r"\frown": "⌢",
    r"\smile": "⌣",
    r"\clubsuit": "♣",
    r"\diamondsuit": "♢",
    r"\heartsuit": "♡",
    r"\spadesuit": "♠",
    r"\S": "§",
    r"\P": "¶",
    r"\copyright": "©",
    r"\registered": "®",
    r"\circledR": "®",
    r"\circledS": "Ⓢ",
    r"\pounds": "£",
    r"\yen": "¥",
    r"\euro": "€",
    r"\AA": "Å",
    r"\aa": "å",
    r"\AE": "Æ",
    r"\ae": "æ",
    r"\OE": "Œ",
    r"\oe": "œ",
    r"\O": "Ø",
    r"\o": "ø",
    r"\ss": "ß",
    # Lowercase Greek
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ϵ",
    r"\varepsilon": "ε",
    r"\zeta": "ζ",
    r"\eta": "η",
    r"\theta": "θ",
    r"\vartheta": "ϑ",
    r"\iota": "ι",
    r"\kappa": "κ",
    r"\varkappa": "ϰ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\nu": "ν",
    r"\xi": "ξ",
    r"\omicron": "ο",
    r"\pi": "π",
    r"\varpi": "ϖ",
    r"\rho": "ρ",
    r"\varrho": "ϱ",
    r"\sigma": "σ",
    r"\varsigma": "ς",
    r"\tau": "τ",
    r"\upsilon": "υ",
    r"\phi": "ϕ",
    r"\varphi": "φ",
    r"\chi": "χ",
    r"\psi": "ψ",
    r"\omega": "ω",
    r"\digamma": "ϝ",
    # Uppercase Greek
    r"\Alpha": "Α",
    r"\Beta": "Β",
    r"\Gamma": "Γ",
    r"\Delta": "Δ",
    r"\Epsilon": "Ε",
    r"\Zeta": "Ζ",
    r"\Eta": "Η",
    r"\Theta": "Θ",
    r"\varTheta": "ϴ",
    r"\Iota": "Ι",
    r"\Kappa": "Κ",
    r"\Lambda": "Λ",
    r"\Mu": "Μ",
    r"\Nu": "Ν",
    r"\Xi": "Ξ",
    r"\Omicron": "Ο",
    r"\Pi": "Π",
    r"\Rho": "Ρ",
    r"\Sigma": "Σ",
    r"\Tau": "Τ",
    r"\Upsilon": "Υ",
    r"\Phi": "Φ",
    r"\Chi": "Χ",
    r"\Psi": "Ψ",
    r"\Omega": "Ω",
    # Named math functions
    r"\sin": "sin",
    r"\cos": "cos",
    r"\tan": "tan",
    r"\cot": "cot",
    r"\sec": "sec",
    r"\csc": "csc",
    r"\arcsin": "arcsin",
    r"\arccos": "arccos",
    r"\arctan": "arctan",
    r"\arccot": "arccot",
    r"\arcsec": "arcsec",
    r"\arccsc": "arccsc",
    r"\sinh": "sinh",
    r"\cosh": "cosh",
    r"\tanh": "tanh",
    r"\coth": "coth",
    r"\sech": "sech",
    r"\csch": "csch",
    r"\arsinh": "arsinh",
    r"\arcosh": "arcosh",
    r"\artanh": "artanh",
    r"\asinh": "asinh",
    r"\acosh": "acosh",
    r"\atanh": "atanh",
    r"\log": "log",
    r"\ln": "ln",
    r"\lg": "lg",
    r"\exp": "exp",
    r"\lim": "lim",
    r"\limsup": "lim sup",
    r"\liminf": "lim inf",
    r"\sup": "sup",
    r"\inf": "inf",
    r"\min": "min",
    r"\max": "max",
    r"\argmin": "arg min",
    r"\argmax": "arg max",
    r"\det": "det",
    r"\dim": "dim",
    r"\ker": "ker",
    r"\coker": "coker",
    r"\im": "im",
    r"\hom": "hom",
    r"\Hom": "Hom",
    r"\End": "End",
    r"\Aut": "Aut",
    r"\gcd": "gcd",
    r"\lcm": "lcm",
    r"\deg": "deg",
    r"\arg": "arg",
    r"\Pr": "Pr",
    r"\rank": "rank",
    r"\tr": "tr",
    r"\Tr": "Tr",
    r"\diag": "diag",
    r"\sgn": "sgn",
    r"\sign": " sign",
    r"\erf": "erf",
    r"\erfc": "erfc",
    r"\bmod": " mod ",
    r"\mod": " mod ",
    # Spacing & formatting ignored tokens
    r"\displaystyle": "",
    r"\textstyle": "",
    r"\scriptstyle": "",
    r"\scriptscriptstyle": "",
    r"\limits": "",
    r"\nolimits": "",
    r"\noindent": "",
    r"\quad": "  ",
    r"\qquad": "    ",
    r"\enspace": " ",
    r"\thinspace": " ",
    r"\medspace": " ",
    r"\thickspace": " ",
    r"\,": " ",
    r"\;": " ",
    r"\:": " ",
    r"\ ": " ",
    r"\!": "",
    r"~": " ",
}

BLACKBOARD_BOLD: Dict[str, str] = {
    "A": "𝔸",
    "B": "𝔹",
    "C": "ℂ",
    "D": "𝔻",
    "E": "𝔼",
    "F": "𝔽",
    "G": "𝔾",
    "H": "ℍ",
    "I": "𝕀",
    "J": "𝕁",
    "K": "𝕂",
    "L": "𝕃",
    "M": "𝕄",
    "N": "ℕ",
    "O": "𝕆",
    "P": "ℙ",
    "Q": "ℚ",
    "R": "ℝ",
    "S": "𝕊",
    "T": "𝕋",
    "U": "𝕌",
    "V": "𝕍",
    "W": "𝕎",
    "X": "𝕏",
    "Y": "𝕐",
    "Z": "ℤ",
    "k": "𝕜",
    "0": "𝟘",
    "1": "𝟙",
    "2": "𝟚",
    "3": "𝟛",
    "4": "𝟜",
    "5": "𝟝",
    "6": "𝟞",
    "7": "𝟟",
    "8": "𝟠",
    "9": "𝟡",
}

CALLIGRAPHIC_MAP: Dict[str, str] = {
    "A": "𝒜",
    "B": "ℬ",
    "C": "𝒞",
    "D": "𝒟",
    "E": "ℰ",
    "F": "ℱ",
    "G": "𝒢",
    "H": "ℋ",
    "I": "ℐ",
    "J": "𝒥",
    "K": "𝒦",
    "L": "ℒ",
    "M": "ℳ",
    "N": "𝒩",
    "O": "𝒪",
    "P": "𝒫",
    "Q": "𝒬",
    "R": "ℛ",
    "S": "𝒮",
    "T": "𝒯",
    "U": "𝒰",
    "V": "𝒱",
    "W": "𝒲",
    "X": "𝒳",
    "Y": "𝒴",
    "Z": "𝒵",
}

FRAKTUR_MAP: Dict[str, str] = {
    "A": "𝔄",
    "B": "𝔅",
    "C": "ℭ",
    "D": "𝔇",
    "E": "𝔈",
    "F": "𝔉",
    "G": "𝔊",
    "H": "ℌ",
    "I": "ℑ",
    "J": "𝔍",
    "K": "𝔎",
    "L": "𝔏",
    "M": "𝔐",
    "N": "𝔑",
    "O": "𝔒",
    "P": "𝔓",
    "Q": "𝔔",
    "R": "ℜ",
    "S": "𝔖",
    "T": "𝔗",
    "U": "𝔘",
    "V": "𝔙",
    "W": "𝔚",
    "X": "𝔛",
    "Y": "𝔜",
    "Z": "ℨ",
    "a": "𝔞",
    "b": "𝔟",
    "c": "𝔠",
    "d": "𝔡",
    "e": "𝔢",
    "f": "𝔣",
    "g": "𝔤",
    "h": "𝔥",
    "i": "𝔦",
    "j": "𝔧",
    "k": "𝔨",
    "l": "𝔩",
    "m": "𝔪",
    "n": "𝔫",
    "o": "𝔬",
    "p": "𝔭",
    "q": "𝔮",
    "r": "𝔯",
    "s": "𝔰",
    "t": "𝔱",
    "u": "𝔲",
    "v": "𝔳",
    "w": "𝔴",
    "x": "𝔵",
    "y": "𝔶",
    "z": "𝔷",
}

SUPERSCRIPT_MAP: Dict[str, str] = {
    "0": "⁰",
    "1": "¹",
    "2": "²",
    "3": "³",
    "4": "⁴",
    "5": "⁵",
    "6": "⁶",
    "7": "⁷",
    "8": "⁸",
    "9": "⁹",
    "+": "⁺",
    "-": "⁻",
    "−": "⁻",
    "=": "⁼",
    "(": "⁽",
    ")": "⁾",
    "a": "ᵃ",
    "b": "ᵇ",
    "c": "ᶜ",
    "d": "ᵈ",
    "e": "ᵉ",
    "f": "ᶠ",
    "g": "ᵍ",
    "h": "ʰ",
    "i": "ⁱ",
    "j": "ʲ",
    "k": "ᵏ",
    "l": "ˡ",
    "m": "ᵐ",
    "n": "ⁿ",
    "o": "ᵒ",
    "p": "ᵖ",
    "r": "ʳ",
    "s": "ˢ",
    "t": "ᵗ",
    "u": "ᵘ",
    "v": "ᵛ",
    "w": "ʷ",
    "x": "ˣ",
    "y": "ʸ",
    "z": "ᶻ",
    "A": "ᴬ",
    "B": "ᴮ",
    "D": "ᴰ",
    "E": "ᴱ",
    "G": "ᴳ",
    "H": "ᴴ",
    "I": "ᴵ",
    "J": "ᴶ",
    "K": "ᴷ",
    "L": "ᴸ",
    "M": "ᴹ",
    "N": "ᴺ",
    "O": "ᴼ",
    "P": "ᴾ",
    "R": "ᴿ",
    "T": "ᵀ",
    "U": "ᵁ",
    "V": "ⱽ",
    "W": "ᵂ",
    "α": "ᵅ",
    "β": "ᵝ",
    "γ": "ᵞ",
    "δ": "ᵟ",
    "ϵ": "ᵋ",
    "ε": "ᵋ",
    "θ": "ᶿ",
    "ι": "ᶥ",
    "ϕ": "ᵠ",
    "φ": "ᵠ",
    "χ": "ᵡ",
}

SUBSCRIPT_MAP: Dict[str, str] = {
    "0": "₀",
    "1": "₁",
    "2": "₂",
    "3": "₃",
    "4": "₄",
    "5": "₅",
    "6": "₆",
    "7": "₇",
    "8": "₈",
    "9": "₉",
    "+": "₊",
    "-": "₋",
    "−": "₋",
    "=": "₌",
    "(": "₍",
    ")": "₎",
    "a": "ₐ",
    "e": "ₑ",
    "h": "ₕ",
    "i": "ᵢ",
    "j": "ⱼ",
    "k": "ₖ",
    "l": "ₗ",
    "m": "ₘ",
    "n": "ₙ",
    "o": "ₒ",
    "p": "ₚ",
    "r": "ᵣ",
    "s": "ₛ",
    "t": "ₜ",
    "u": "ᵤ",
    "v": "ᵥ",
    "x": "ₓ",
    "β": "ᵦ",
    "γ": "ᵧ",
    "ρ": "ᵨ",
    "ϕ": "ᵩ",
    "φ": "ᵩ",
    "χ": "ᵪ",
}

VULGAR_FRACTIONS: Dict[tuple[str, str], str] = {
    ("1", "2"): "½",
    ("1", "3"): "⅓",
    ("2", "3"): "⅔",
    ("1", "4"): "¼",
    ("3", "4"): "¾",
    ("1", "5"): "⅕",
    ("2", "5"): "⅖",
    ("3", "5"): "⅗",
    ("4", "5"): "⅘",
    ("1", "6"): "⅙",
    ("5", "6"): "⅚",
    ("1", "7"): "⅐",
    ("1", "8"): "⅛",
    ("3", "8"): "⅜",
    ("5", "8"): "⅝",
    ("7", "8"): "⅞",
    ("1", "9"): "⅑",
    ("1", "10"): "⅒",
}

# Extensible arrow definitions: command -> (left_cap, shaft_char, right_cap)
# Uses U+2212 (math minus '−') for single-line shafts so the shaft aligns seamlessly
# with U+2192 ('→') and U+2190 ('←') on the font math axis.
EXTENSIBLE_ARROWS: Dict[str, tuple[str, str, str]] = {
    "xrightarrow": ("", "−", "→"),
    "xleftarrow": ("←", "−", ""),
    "xleftrightarrow": ("←", "−", "→"),
    "xRightarrow": ("", "═", "⇒"),
    "xLeftarrow": ("⇐", "═", ""),
    "xLeftrightarrow": ("⇐", "═", "⇒"),
    "xhookrightarrow": ("↪", "−", "→"),
    "xhookleftarrow": ("←", "−", "↩"),
    "xmapsto": ("⊢", "−", "→"),
    "xtwoheadrightarrow": ("", "−", "↠"),
    "xtwoheadleftarrow": ("↞", "−", ""),
    "xrightharpoonup": ("", "−", "⇀"),
    "xrightharpoondown": ("", "−", "⇁"),
    "xleftharpoonup": ("↼", "−", ""),
    "xleftharpoondown": ("↽", "−", ""),
    "xrightleftharpoons": ("", "−", "⇌"),
    "xleftrightharpoons": ("", "−", "⇋"),
    "xtofrom": ("", "−", "⇄"),
    "xlongequal": ("", "═", ""),
}

_EXT_ARROW_NAMES = "|".join(sorted(EXTENSIBLE_ARROWS.keys(), key=len, reverse=True))
_EXT_ARROW_RE = re.compile(
    rf"\\({_EXT_ARROW_NAMES})\s*(?:\[([^\[\]]*)\])?\s*\{{([^{{}}]*)\}}"
)
_EXT_ARROW_BARE_RE = re.compile(
    rf"\\({_EXT_ARROW_NAMES})(?:\[([^\[\]]*)\])?(?!\s*\{{)([a-zA-Z0-9_]+)?"
)

# Combining accents: command -> combining unicode char
ACCENT_COMBINING: Dict[str, str] = {
    "hat": "\u0302",
    "widehat": "\u0302",
    "tilde": "\u0303",
    "widetilde": "\u0303",
    "bar": "\u0304",
    "overline": "\u0305",
    "vec": "\u20d7",
    "overrightarrow": "\u20d7",
    "overleftarrow": "\u20d6",
    "dot": "\u0307",
    "ddot": "\u0308",
    "dddot": "\u20db",
    "acute": "\u0301",
    "grave": "\u0300",
    "check": "\u030c",
    "widecheck": "\u030c",
    "breve": "\u0306",
    "mathring": "\u030a",
    "underline": "\u0332",
    "cancel": "\u0338",
    "bcancel": "\u0338",
    "xcancel": "\u0336",
}
_ACCENT_NAMES = "|".join(sorted(ACCENT_COMBINING.keys(), key=len, reverse=True))
_ACCENT_RE = re.compile(rf"\\({_ACCENT_NAMES})\s*\{{([^{{}}]*)\}}")

# Sort commands longest-first so \longleftrightarrow matches before \leftarrow, etc.
_SORTED_COMMANDS = sorted(LATEX_SYMBOLS.keys(), key=len, reverse=True)
_CMD_PATTERN = re.compile(
    "|".join(
        re.escape(cmd) + (r"(?![a-zA-Z])" if cmd[-1].isalpha() else "")
        for cmd in _SORTED_COMMANDS
    )
)

# Broken box-drawing arrow patterns: U+2500 ('─') adjacent to math arrows ('→', '←', '↔')
_BOX_CORNERS = "╭╮╰╯│├┤┬┴┼┌┐└┘"
_BOX_ARROW_RIGHT_RE = re.compile(rf"(?<![{_BOX_CORNERS}])─+(?=[→↔])")
_BOX_ARROW_LEFT_RE = re.compile(rf"(?<=[←↔])─+(?![{_BOX_CORNERS}])")
_BOX_ARROW_LABELED_RIGHT_RE = re.compile(
    rf"(?<![{_BOX_CORNERS}])(─+)(\s?[^\s─←→↔{_BOX_CORNERS}]+\s?)(−+)(?=[→↔])"
)
_BOX_ARROW_LABELED_LEFT_RE = re.compile(
    rf"(?<=[←↔])(−+)(\s?[^\s─←→↔{_BOX_CORNERS}]+\s?)(─+)(?![{_BOX_CORNERS}])"
)


def normalize_box_arrows(text: str) -> str:
    """
    Replace box-drawing horizontal dashes '─' (U+2500) directly forming shafts of
    math arrows '→' (U+2192), '←' (U+2190), '↔' (U+2194) with math minus '−' (U+2212)
    of the exact same character count so the shaft aligns with the arrowhead on the math axis.
    """
    if "─" not in text or not any(a in text for a in ("→", "←", "↔")):
        return text
    s = _BOX_ARROW_RIGHT_RE.sub(lambda m: "−" * len(m.group(0)), text)
    s = _BOX_ARROW_LEFT_RE.sub(lambda m: "−" * len(m.group(0)), s)
    if "─" in s:
        s = _BOX_ARROW_LABELED_RIGHT_RE.sub(
            lambda m: ("−" * len(m.group(1))) + m.group(2) + m.group(3), s
        )
        s = _BOX_ARROW_LABELED_LEFT_RE.sub(
            lambda m: m.group(1) + m.group(2) + ("−" * len(m.group(3))), s
        )
    return s


def _format_extensible_arrow(cmd: str, above: str, below: str = "") -> str:
    left_cap, shaft, right_cap = EXTENSIBLE_ARROWS[cmd]
    above_clean = _latex_line_to_unicode(above.strip()) if above else ""
    below_clean = _latex_line_to_unicode(below.strip()) if below else ""

    if above_clean and below_clean:
        label = f"{above_clean}/{below_clean}"
    elif above_clean:
        label = above_clean
    elif below_clean:
        label = below_clean
    else:
        label = ""

    if not label:
        return f"{left_cap}{shaft * 2}{right_cap}"
    return f"{left_cap}{shaft * 2}{label}{shaft * 2}{right_cap}"


def _convert_super_sub(expr: str) -> str:
    """Convert ^x, ^{...}, _x, _{...} into Unicode superscripts and subscripts where possible."""

    def _replace_sup(match: re.Match[str]) -> str:
        inner = match.group(1) if match.group(1) is not None else match.group(2)
        inner_clean = inner.strip() if inner else ""
        if inner_clean == "\\prime" or inner_clean == "'":
            return "′"
        if inner_clean and all(ch in SUPERSCRIPT_MAP for ch in inner_clean):
            return "".join(SUPERSCRIPT_MAP[ch] for ch in inner_clean)
        return f"^({inner_clean})" if len(inner_clean) > 1 else f"^{inner_clean}"

    def _replace_sub(match: re.Match[str]) -> str:
        inner = match.group(1) if match.group(1) is not None else match.group(2)
        inner_clean = inner.strip() if inner else ""
        if inner_clean and all(ch in SUBSCRIPT_MAP for ch in inner_clean):
            return "".join(SUBSCRIPT_MAP[ch] for ch in inner_clean)
        return f"_({inner_clean})" if len(inner_clean) > 1 else f"_{inner_clean}"

    expr = re.sub(r"\^(?:\{([^{}]+)\}|([0-9a-zA-Z+\-α-ωΑ-Ω]))", _replace_sup, expr)
    expr = re.sub(r"_(?:\{([^{}]+)\}|([0-9a-zA-Z+\-α-ωΑ-Ω]))", _replace_sub, expr)
    return expr


def _apply_font_map(text: str, mapping: Dict[str, str]) -> str:
    inner = _latex_line_to_unicode(text.strip())
    return "".join(mapping.get(ch, ch) for ch in inner)


def _apply_accent(cmd: str, content: str) -> str:
    comb = ACCENT_COMBINING[cmd]
    inner = _latex_line_to_unicode(content.strip())
    if not inner:
        return ""
    if cmd in ("overline", "underline", "xcancel"):
        return "".join(ch + comb for ch in inner)
    if len(inner) == 1:
        return inner + comb
    return f"({inner}){comb}"


def _convert_environments(expr: str) -> str:
    """Convert LaTeX \\begin{env}...\\end{env} blocks (cases, matrix, aligned, etc.)."""

    def _replace_cases(m: re.Match[str]) -> str:
        body = m.group(2).strip()
        raw_rows = [r.strip() for r in re.split(r"\\\\", body) if r.strip()]
        rendered_rows = []
        for row in raw_rows:
            cols = [_latex_line_to_unicode(c.strip()) for c in row.split("&")]
            cols = [c for c in cols if c]
            if len(cols) >= 2:
                rendered_rows.append(f"{cols[0]}, {cols[1]}")
            elif cols:
                rendered_rows.append(cols[0])
        if "\n" in expr and len(rendered_rows) > 1:
            return "\n".join(
                f"⎧ {r}"
                if i == 0
                else (f"⎩ {r}" if i == len(rendered_rows) - 1 else f"⎨ {r}")
                for i, r in enumerate(rendered_rows)
            )
        return "{ " + "; ".join(rendered_rows) + " }"

    expr = re.sub(
        r"\\begin\{(d?r?cases)\}(.*?)\\end\{\1\}",
        _replace_cases,
        expr,
        flags=re.DOTALL,
    )

    matrix_delims = {
        "matrix": ("(", ")"),
        "smallmatrix": ("(", ")"),
        "pmatrix": ("(", ")"),
        "bmatrix": ("[", "]"),
        "Bmatrix": ("{", "}"),
        "vmatrix": ("|", "|"),
        "Vmatrix": ("‖", "‖"),
    }

    def _replace_matrix(m: re.Match[str]) -> str:
        env = m.group(1)
        body = m.group(2).strip()
        ldelim, rdelim = matrix_delims.get(env, ("[", "]"))
        raw_rows = [r.strip() for r in re.split(r"\\\\", body) if r.strip()]
        rendered_rows = []
        for row in raw_rows:
            cols = [_latex_line_to_unicode(c.strip()) for c in row.split("&")]
            rendered_rows.append(", ".join(cols))
        return f"{ldelim}{'; '.join(rendered_rows)}{rdelim}"

    expr = re.sub(
        r"\\begin\{((?:p|b|B|v|V|small)?matrix)\}(.*?)\\end\{\1\}",
        _replace_matrix,
        expr,
        flags=re.DOTALL,
    )

    def _replace_align(m: re.Match[str]) -> str:
        body = m.group(2).strip()
        raw_rows = [r.strip() for r in re.split(r"\\\\", body) if r.strip()]
        rendered_rows = []
        for row in raw_rows:
            cleaned = re.sub(r"\s*&\s*", " ", row).strip()
            rendered_rows.append(_latex_line_to_unicode(cleaned))
        return "\n".join(rendered_rows) if "\n" in expr else "; ".join(rendered_rows)

    expr = re.sub(
        r"\\begin\{((?:aligned|align\*?|equation\*?|gather\*?|split|multline\*?|array))(?:\{[^{}]*\})?\}(.*?)\\end\{\1\}",
        _replace_align,
        expr,
        flags=re.DOTALL,
    )
    return expr


def _latex_line_to_unicode(expr: str) -> str:
    """Convert a single-line LaTeX math expression into a clean Unicode string."""
    s = expr.strip()
    if not s:
        return ""

    if "\\begin{" in s:
        s = _convert_environments(s)

    # Strip \left, \right, \middle, and sizing prefixes (\big, \bigl, \bigr, \Big, etc.)
    s = re.sub(
        r"\\(?:left|right|middle|[bB]ig(?:g)?[lr]?)\b\s*(?:\\([|.])|([|.]))?",
        lambda m: "‖" if m.group(1) == "|" else ("|" if m.group(2) == "|" else ""),
        s,
    )

    def _replace_sqrt(m: re.Match[str]) -> str:
        deg = _latex_line_to_unicode(m.group(1).strip()) if m.group(1) else ""
        inner = _latex_line_to_unicode(m.group(2).strip())
        if deg == "3":
            deg_prefix = "∛"
        elif deg == "4":
            deg_prefix = "∜"
        elif deg:
            deg_sup = _convert_super_sub(f"^{{{deg}}}")
            deg_prefix = f"{deg_sup}√"
        else:
            deg_prefix = "√"
        if len(inner) <= 1 or inner.isalnum():
            return f"{deg_prefix}{inner}"
        return f"{deg_prefix}({inner})"

    def _replace_frac(m: re.Match[str]) -> str:
        num = _latex_line_to_unicode(m.group(1).strip())
        den = _latex_line_to_unicode(m.group(2).strip())
        if (num, den) in VULGAR_FRACTIONS:
            return VULGAR_FRACTIONS[(num, den)]
        num_str = (
            f"({num})"
            if (" " in num or "+" in num or "-" in num or "−" in num)
            else num
        )
        den_str = (
            f"({den})"
            if (" " in den or "+" in den or "-" in den or "−" in den)
            else den
        )
        return f"{num_str}/{den_str}"

    def _replace_overset(m: re.Match[str]) -> str:
        top = _latex_line_to_unicode(m.group(1).strip())
        base = _latex_line_to_unicode(m.group(2).strip())
        if base in ("→", "⟶"):
            return _format_extensible_arrow("xrightarrow", top)
        if base in ("←", "⟵"):
            return _format_extensible_arrow("xleftarrow", top)
        if base in ("↔", "⟷"):
            return _format_extensible_arrow("xleftrightarrow", top)
        if base in ("⇒", "⟹"):
            return _format_extensible_arrow("xRightarrow", top)
        if base in ("⇐", "⟸"):
            return _format_extensible_arrow("xLeftarrow", top)
        if base in ("⇔", "⟺"):
            return _format_extensible_arrow("xLeftrightarrow", top)
        if base == "=" and top in ("def", "Δ", "△", "?", "."):
            return {"def": "≝", "Δ": "≜", "△": "≜", "?": "≟", ".": "≐"}[top]
        return _convert_super_sub(f"{base}^{{{top}}}")

    def _replace_underset(m: re.Match[str]) -> str:
        bot = _latex_line_to_unicode(m.group(1).strip())
        base = _latex_line_to_unicode(m.group(2).strip())
        return _convert_super_sub(f"{base}_{{{bot}}}")

    # Iteratively resolve innermost brace-taking macros and super/subscripts
    for _ in range(4):
        # \mathbb{...}, \mathcal{...}, \mathscr{...}, \mathfrak{...}
        s = re.sub(
            r"\\(?:mathbb|Bbb)\{([^{}]*)\}",
            lambda m: _apply_font_map(m.group(1), BLACKBOARD_BOLD),
            s,
        )
        s = re.sub(
            r"\\(?:mathcal|mathscr|cal)\{([^{}]*)\}",
            lambda m: _apply_font_map(m.group(1), CALLIGRAPHIC_MAP),
            s,
        )
        s = re.sub(
            r"\\(?:mathfrak|frak)\{([^{}]*)\}",
            lambda m: _apply_font_map(m.group(1), FRAKTUR_MAP),
            s,
        )

        # Text/font wrappers: \text{...}, \mathrm{...}, \mathbf{...}, \operatorname*{...}, etc.
        s = re.sub(
            r"\\(?:text(?:rm|bf|it|sf|tt|sc|normal)?|mbox|hbox|mathrm|mathbf|mathit|mathsf|mathtt|mathnormal|boldsymbol|bm|emph|operatorname\*?)\s*\{([^{}]*)\}",
            r"\1",
            s,
        )

        # Accents: \hat{x}, \bar{x}, \vec{x}, \tilde{x}, \dot{x}, \overline{x}, etc.
        s = _ACCENT_RE.sub(lambda m: _apply_accent(m.group(1), m.group(2)), s)

        # \sqrt[n]{...} and \sqrt{...}
        s = re.sub(r"\\sqrt\s*(?:\[([^\[\]]*)\])?\s*\{([^{}]+)\}", _replace_sqrt, s)

        # \frac{a}{b}, \dfrac{a}{b}, \tfrac{a}{b}, \cfrac{a}{b}, \nicefrac{a}{b}, \sfrac{a}{b}
        s = re.sub(
            r"\\(?:[dtc]|nice|s)?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}",
            _replace_frac,
            s,
        )

        # \binom{n}{k}, \dbinom{n}{k}, \tbinom{n}{k}
        s = re.sub(
            r"\\(?:d|t)?binom\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
            lambda m: (
                f"C({_latex_line_to_unicode(m.group(1))}, {_latex_line_to_unicode(m.group(2))})"
            ),
            s,
        )

        # \pmod{n} and \pod{n}
        s = re.sub(
            r"\\pmod\s*\{([^{}]*)\}",
            lambda m: f" (mod {_latex_line_to_unicode(m.group(1))})",
            s,
        )
        s = re.sub(
            r"\\pod\s*\{([^{}]*)\}",
            lambda m: f" ({_latex_line_to_unicode(m.group(1))})",
            s,
        )

        # \overbrace{x}^{y} and \underbrace{x}_{y}
        s = re.sub(
            r"\\(?:overbrace|underbrace)\s*\{([^{}]*)\}\s*(?:[\^_]\s*\{([^{}]*)\})?",
            lambda m: (
                f"{_latex_line_to_unicode(m.group(1))} ({_latex_line_to_unicode(m.group(2))})"
                if m.group(2)
                else _latex_line_to_unicode(m.group(1))
            ),
            s,
        )

        # Extensible arrows: \xrightarrow[below]{above}, \xleftarrow{above}, etc.
        if any(cmd in s for cmd in EXTENSIBLE_ARROWS):
            s = _EXT_ARROW_RE.sub(
                lambda m: _format_extensible_arrow(
                    m.group(1), m.group(3) or "", m.group(2) or ""
                ),
                s,
            )

        # \overset{top}{base}, \stackrel{top}{base}, \underset{bot}{base}
        s = re.sub(
            r"\\(?:overset|stackrel)\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
            _replace_overset,
            s,
        )
        s = re.sub(
            r"\\underset\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
            _replace_underset,
            s,
        )

        # Replace LaTeX symbol commands and super/subscripts so inner tokens simplify
        s = _CMD_PATTERN.sub(lambda m: LATEX_SYMBOLS[m.group(0)], s)
        s = _convert_super_sub(s)

    # Bare extensible arrows (e.g. \xrightarrowpredicate or \xrightarrow without {})
    if any(cmd in s for cmd in EXTENSIBLE_ARROWS):
        s = _EXT_ARROW_BARE_RE.sub(
            lambda m: _format_extensible_arrow(
                m.group(1), m.group(3) or "", m.group(2) or ""
            ),
            s,
        )

    # Clean up remaining grouping braces {x} -> x
    for _ in range(2):
        s = _convert_super_sub(s)
        s = re.sub(r"\{([^{}]*)\}", r"\1", s)

    # Normalize any box-drawing arrow shafts to math minus
    s = normalize_box_arrows(s)

    # Collapse redundant horizontal whitespace
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s


def latex_to_unicode(expr: str) -> str:
    """Convert a single-line or multi-line LaTeX math expression into Unicode."""
    s = expr.strip()
    if "\\begin{" in s:
        s = _convert_environments(s)
    if "\\\\" in s and "\n" in s:
        s = s.replace("\\\\", "\n")
    elif "\\\\" in s:
        s = " ; ".join(part.strip() for part in s.split("\\\\") if part.strip())
    if "\n" in s:
        lines = [_latex_line_to_unicode(ln) for ln in s.splitlines() if ln.strip()]
        return "\n".join(lines)
    return _latex_line_to_unicode(s)


_INLINE_STANDALONE_LATEX_RE = re.compile(
    rf"^\\(?:{_EXT_ARROW_NAMES})(?:\s*\[[^\[\]]*\])?\s*(?:\{{[^{{}}]*\}}|[a-zA-Z0-9_]+)"
)


def _math_inline_rule(state: StateInline, silent: bool) -> bool:
    """
    markdown-it inline rule for `$...$`, `$$...$$`, `\\(...\\)`, `\\[...\\]`,
    and standalone extensible arrow macros.
    Follows Pandoc / GitHub `tex_math_dollars` delimiter rules so currency like
    `$100 and $200` is never mistaken for math.
    """
    src = state.src
    pos = state.pos
    max_pos = state.posMax

    if src[pos] == "\\":
        if pos + 1 < max_pos and src[pos + 1] in ("(", "["):
            is_bracket = src[pos + 1] == "["
            close_delim = "\\]" if is_bracket else "\\)"
            start = pos + 2
            end = src.find(close_delim, start)
            if end != -1 and end > start:
                raw_expr = src[start:end]
                # Inline \[...\] in Markdown is commonly used to escape literal brackets (e.g. \[1\]);
                # only treat inline \[...\] as math if it contains LaTeX commands or math operators.
                has_math = "\\" in raw_expr or any(c in raw_expr for c in "^_+=<>")
                if (not is_bracket and "\n" not in raw_expr) or (
                    is_bracket and has_math
                ):
                    if not silent:
                        state.pending += latex_to_unicode(raw_expr)
                    state.pos = end + 2
                    return True
        m = _INLINE_STANDALONE_LATEX_RE.match(src[pos:max_pos])
        if m:
            if not silent:
                state.pending += latex_to_unicode(m.group(0))
            state.pos = pos + m.end()
            return True
        return False

    if src[pos] != "$":
        return False

    # Check if $$...$$ or $...$
    is_double = (pos + 1 < max_pos) and (src[pos + 1] == "$")
    delim = "$$" if is_double else "$"
    delim_len = 2 if is_double else 1
    start = pos + delim_len

    if start >= max_pos:
        return False

    if not is_double:
        # Opening $ must not be followed immediately by whitespace or another $
        first_ch = src[start]
        if first_ch in (" ", "\t", "\n", "$"):
            return False
        # Opening $ must not be preceded by an alphanumeric char or $
        if pos > 0 and (src[pos - 1].isalnum() or src[pos - 1] == "$"):
            return False

    # Scan for closing delimiter
    search_pos = start
    end = -1
    while search_pos < max_pos:
        idx = src.find(delim, search_pos)
        if idx == -1:
            return False
        # Ignore escaped \$
        backslashes = 0
        k = idx - 1
        while k >= start and src[k] == "\\":
            backslashes += 1
            k -= 1
        if backslashes % 2 == 1:
            search_pos = idx + delim_len
            continue
        end = idx
        break

    if end == -1 or end == start:
        return False

    raw_expr = src[start:end]
    if "\n" in raw_expr and not is_double:
        return False

    if not is_double:
        # Closing $ must not be preceded by whitespace
        if src[end - 1] in (" ", "\t", "\n"):
            return False
        # Closing $ must not be followed by a digit or alphanumeric char (e.g. $100 and $200)
        after_idx = end + delim_len
        if after_idx < max_pos and (src[after_idx].isdigit() or src[after_idx] == "$"):
            return False
        # Purely numeric content like $100$ without operators/commands: if followed by words, keep math,
        # but if raw_expr contains spaces and no math commands/operators, be conservative
        if (
            " " in raw_expr
            and "\\" not in raw_expr
            and not any(c in raw_expr for c in "+-=<>^_*/()")
        ):
            return False

    if not silent:
        rendered = latex_to_unicode(raw_expr)
        state.pending += rendered

    state.pos = end + delim_len
    return True


def _math_block_rule(
    state: StateBlock, start_line: int, end_line: int, silent: bool
) -> bool:
    """
    markdown-it block rule for multi-line display math:
    $$
    ...
    $$
    or
    \\[
    ...
    \\]
    """
    pos = state.bMarks[start_line] + state.tShift[start_line]
    max_pos = state.eMarks[start_line]
    line_text = state.src[pos:max_pos].strip()

    if line_text.startswith("$$"):
        open_delim, close_delim = "$$", "$$"
    elif line_text.startswith(r"\["):
        open_delim, close_delim = r"\[", r"\]"
    else:
        return False

    # Single-line $$ ... $$ or \[ ... \] block
    if (
        len(line_text) > len(open_delim)
        and line_text.endswith(close_delim)
        and len(line_text) >= len(open_delim) + len(close_delim)
    ):
        if silent:
            return True
        state.line = start_line + 1
        inner = line_text[len(open_delim) : -len(close_delim)].strip()
        token_open = state.push("paragraph_open", "p", 1)
        token_open.map = [start_line, state.line]
        token_inline = state.push("inline", "", 0)
        token_inline.content = f"$${inner}$$"
        token_inline.map = [start_line, state.line]
        token_inline.children = []
        state.push("paragraph_close", "p", -1)
        return True

    if line_text != open_delim:
        return False

    # Multi-line $$ ... $$ or \[ ... \]
    next_line = start_line + 1
    found_close = False
    expr_lines = []
    while next_line < end_line:
        l_pos = state.bMarks[next_line] + state.tShift[next_line]
        l_max = state.eMarks[next_line]
        cur = state.src[l_pos:l_max].strip()
        if cur == close_delim:
            found_close = True
            break
        expr_lines.append(cur)
        next_line += 1

    if not found_close:
        return False
    if silent:
        return True

    state.line = next_line + 1
    inner_body = "\n".join(ln for ln in expr_lines if ln.strip())
    token_open = state.push("paragraph_open", "p", 1)
    token_open.map = [start_line, state.line]
    token_inline = state.push("inline", "", 0)
    token_inline.content = f"$${inner_body}$$"
    token_inline.map = [start_line, state.line]
    token_inline.children = []
    state.push("paragraph_close", "p", -1)
    return True


def enable_latex_math(parser: MarkdownIt) -> MarkdownIt:
    """Register inline `$...$` / `$$...$$` / `\\(...\\)` and block `$$...$$` / `\\[...\\]` LaTeX math rules on a MarkdownIt parser."""
    parser.inline.ruler.before("escape", "math_inline", _math_inline_rule)
    parser.block.ruler.before("fence", "math_block", _math_block_rule)
    return parser
