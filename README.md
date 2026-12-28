# dark mapl · maplOS web brand kit

[Download the complete ZIP](https://github.com/hayliewordsman/MapleOS/archive/refs/heads/brand/dark-mapl.zip) and extract it. Open **index.html** to see the logo files, try the type and copy colours. There are no remote font requests, trackers or package dependencies.

## Use on a website

Copy `css/`, `fonts/`, `logos/` and `licences/` together. Link the palette first and add the optional component styles for the example below. The first stylesheet sets the root colour scheme, CSS variables and font faces. The second styles only the named classes and their children.

```html
<link rel="stylesheet" href="css/dark-mapl.css">
<link rel="stylesheet" href="css/components.css">
<link rel="icon" href="logos/maple-logomark.svg">
<body class="mapl-page">
  <img src="logos/maplOS-on-dark.svg" width="132" alt="maplOS">
  <h1 class="mapl-title">Field notes</h1>
  <a class="mapl-button" href="#features">Explore features</a>
</body>
```

## Colour

These are the [Beta 2 shell colours](https://github.com/hayliewordsman/MapleOS/blob/dfed2585400399f4f421ac438873d37b62e2bc1d/shell/MapleUI/Style.qml) for dark mapl. Use the CSS variables directly or import the JSON. The GIMP palette contains the 27 opaque colours. The divider uses CSS alpha last, so the original Qt value `#1CFFFFFF` becomes `#FFFFFF1C`.

| Use | CSS variable | Hex |
| --- | --- | --- |
| Page background | `--mapl-canvas` | #191617 |
| Navigation and boot background | `--mapl-surface` | #211D1E |
| Panel | `--mapl-panel` | #272122 |
| Raised control | `--mapl-raised` | #392E2D |
| Primary text | `--mapl-ink` | #F5EAE0 |
| Secondary text | `--mapl-muted` | #CFBDB2 |
| Primary action and leaf | `--mapl-accent` | #E49B82 |
| Link or selected text | `--mapl-accent-text` | #FFD0BD |
| Keyboard focus | `--mapl-focus` | #FFD49B |

Use canvas text on the accent button. The contrast ratio is 7.97 to 1. Pair each tint with its matching background. [Contrast results](colours/contrast.csv) cover 13 text pairs on solid backgrounds. Recheck contrast over photography and other variable backgrounds.

## Type and marks

- Use **DM Sans** for body copy and controls. Start with 400 for paragraphs, 500 for labels and 600 for buttons. Use **Fraunces** for editorial headings. The shell's note titles use weight 460, optical size 44 and softness 25.
- Use the outlined SVG for the official **maplOS** wordmark. The stem is Fraunces SemiBold, with the sloped final stroke on the m. The suffix is DM Sans Medium. Keep maplOS together and leave a space in mapl technologies and the other product names.
- Files ending in `-on-dark.svg` have light lettering. Files ending in `-on-light.svg` have dark lettering. Preserve the clear centre of the standalone maple leaf. The mapl leaf phone wordmark is a separate asset.
- WOFF2 files are for self-hosting. TTF files are for desktop design tools. The tiny files inside `fonts/wordmark/` contain only the characters needed for the marks. Use the full variable fonts for general text.
- Keep the included SIL Open Font Licence files with the fonts. The font licences apply to the fonts and do not grant rights to the brand marks.
