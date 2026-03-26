Venice UI/UX Design Guidelines
Version 1.0 | Core Design System
1. Core Philosophy: "Editorial Minimalism"
The application utilizes a highly refined, warm, paper-like aesthetic. Unlike harsh, high-contrast SaaS applications, this design language borrows from high-end editorial print. It is designed to reduce eye strain during long reading sessions and evoke a sense of calm, intellectual focus.
Key Tenets:
Content is King: The UI should recede into the background. Chrome (borders, buttons, backgrounds) must never compete with the content.
Warmth over Sterility: We use sepia/cream undertones rather than pure whites or cool grays.
Subtle Affordances: Interactive elements reveal themselves through proximity and hover states rather than loud, permanent visual weight.
2. Color System
Our palette is strictly controlled. Do not introduce new hex codes. Always use the semantic CSS variables provided in the global stylesheet.
Backgrounds:
bg-venice-main (#F3F1EA): The primary canvas. A warm, paper-like cream.
bg-venice-sidebar (#EAE7DF): Slightly darker to establish structural hierarchy without heavy drop shadows.
bg-venice-input (#FBFBF9): The brightest element on the screen, drawing the eye naturally to the primary action area.
bg-venice-user-msg (#E2DFD6): A distinct but harmonious shade to differentiate user input from AI output.
Typography & Icons:
text-venice-text (#1C1C1A): Deep charcoal. Never use pure black (#000000); charcoal reduces eye fatigue.
text-venice-muted (#7A7A75): Warm gray for secondary text, timestamps, and inactive icons.
Interaction & Accents:
bg-venice-hover (#DFDCD2): Used for button hovers and selected states.
border-venice-border (#DCD9D0): Extremely subtle dividers.
text-venice-accent / bg-venice-accent (#E85D4E): A muted coral/red. Used very sparingly for primary actions (like the submit button) or Pro features.
3. Typography
We use a dual-typeface system to balance technical utility with editorial elegance.
Display / Headings (font-serif):
Used for the logo, empty state titles (e.g., "Deep Research"), and major section headers.
Styling: Keep tracking tight (tracking-tight).
Body / UI (font-sans):
Used for all chat content, inputs, and UI labels.
Styling: Base size is text-[15px] with a leading-relaxed line height. This specific sizing is crucial for readability.
Hierarchy Rules: Do not use bold weights excessively. Rely on color (venice-text vs venice-muted) and size to establish hierarchy before reaching for font weight.
4. Layout & Spacing
The Reading Column: Main content (chat messages, research results) must always be constrained to a maximum width (e.g., max-w-3xl). Humans struggle to read lines of text that stretch across wide monitors.
The Input Gradient: The bottom input area must always sit on a gradient fade (bg-gradient-to-t from-venice-main via-venice-main to-transparent). This ensures that as users scroll, text disappears smoothly behind the input rather than colliding with a harsh line.
Sidebar: Keep the sidebar collapsible. Use transition-all duration-300 for smooth width adjustments.
5. Component Guidelines
Buttons & Controls
Primary Actions: bg-venice-accent text-white rounded-lg. Hover state should deepen the color slightly (e.g., hover:bg-red-500).
Secondary/Ghost Actions: Transparent background, text-venice-muted. On hover, apply bg-venice-hover and shift text to text-venice-text.
Border Radius:
rounded-lg (8px) for standard inputs, chat bubbles, and large buttons.
rounded-md (6px) for small utility buttons (like message actions).
rounded-full for circular icon-only toggle buttons.
Inputs & Forms
Inputs should have a subtle shadow (shadow-sm) and a border (border-venice-border).
Focus States: Do not use default blue browser outlines. Use focus-within:ring-1 focus-within:ring-venice-border to maintain the warm palette.
Icons
Use the Lucide React library exclusively.
Sizing:
14px or 15px for inline message actions.
16px or 18px for sidebar navigation and input controls.
48px for empty state illustrations.
Color: Icons should default to text-venice-muted and transition to text-venice-text on hover.
6. Motion & Interaction
Speed: All color and background transitions should be snappy but smooth. Apply transition-colors to all interactive elements.
Progressive Disclosure: Hide secondary actions until needed. For example, message action buttons (Copy, Edit, Like) should remain hidden or at a lower opacity until the user hovers over the message group (group-hover:opacity-100).
Loading States: Avoid generic spinning loaders. Use the pulsing dot animation (animate-pulse) with staggered delays for a more conversational, "typing" feel.
Page Transitions: When switching between major views (e.g., Web Search to Deep Research), use a subtle fade-in (animate-in fade-in duration-300).
How to use this guide: Whenever you ask me to build a new feature, component, or page, I will reference these exact rules to ensure the new addition feels like a native, seamless part of the application.
that is good but you did not mention how the buton, input box and otehr UI comppoent must be
Gemini 3.1 Pro Preview
Ran for 29s
lightbulb
Thought for 29 seconds
You are absolutely right. A true design system needs atomic-level precision. Let's drill down into the exact anatomy of our UI components.
As a veteran designer, I always tell my teams: "Consistency in the micro-interactions creates trust in the macro-experience."


Version 1.1 | Component Anatomy
1. Buttons
Buttons in this application avoid harsh drop-shadows and rely on subtle background color shifts to indicate interactivity.
A. Primary Action Button
Used strictly for the most important action on the screen (e.g., sending a prompt, starting research).
Anatomy: Solid accent color, white icon/text, slight hover darkening.
Base Classes: bg-venice-accent text-white transition-colors
Sizing (Icon only): p-2 rounded-lg
Sizing (With Text): px-4 py-1.5 rounded-md text-sm font-medium
Hover State: hover:bg-red-500
Disabled State: bg-venice-hover text-venice-muted cursor-not-allowed
B. Secondary / Ghost Button
Used for sidebar navigation, menu items, and secondary actions.
Anatomy: Transparent background, muted text, subtle background fill on hover.
Base Classes: flex items-center gap-2 text-sm transition-colors text-venice-muted
Sizing: px-3 py-2 rounded-lg w-full
Hover State: hover:bg-venice-hover hover:text-venice-text
Active/Selected State: bg-venice-hover font-medium text-venice-text
C. Micro-Action Button (Icon Only)
Used for inline message actions (Copy, Edit, Refresh) and input attachments.
Anatomy: Very small padding, icon only, invisible until hovered or grouped.
Base Classes: text-venice-muted transition-colors rounded-md
Sizing: p-1.5
Hover State: hover:bg-venice-hover hover:text-venice-text
D. Pill / Selector Button
Used for dropdown triggers like the Model Selector ("Auto").
Anatomy: Distinct background to look like a clickable badge.
Base Classes: flex items-center gap-1.5 text-sm font-medium transition-colors bg-venice-hover
Sizing: px-3 py-1.5 rounded-lg
Hover State: hover:bg-[#D5D2C8] (A slightly darker shade of the hover color)
2. Input Fields & Textareas
Inputs in this design system are constructed using a "Container + Naked Input" pattern. We style the wrapper div to look like the input, and make the actual <input> or <textarea> transparent and borderless.
A. The Main Chat Composer
Container Anatomy: A structured box with a subtle shadow that glows slightly on focus.
Container Classes: w-full bg-venice-input border border-venice-border rounded-lg shadow-sm p-2 flex flex-col transition-shadow
Container Focus State: focus-within:ring-1 focus-within:ring-venice-border
Textarea Anatomy: Auto-expanding, transparent, no outline.
Textarea Classes: w-full bg-transparent resize-none outline-none p-2 text-[15px] placeholder:text-venice-muted min-h-[44px] max-h-[200px]
B. Standard Search / Text Input
Container Anatomy: Single-line wrapper, often with a leading icon.
Container Classes: bg-venice-input border border-venice-border rounded-lg shadow-sm p-2 flex items-center transition-shadow focus-within:ring-1 focus-within:ring-venice-border
Input Classes: flex-1 bg-transparent outline-none text-[15px] placeholder:text-venice-muted
3. Chat Bubbles & Messaging
The reading experience is the core of the app. Messages must feel like reading a well-typeset book.
A. User Message Bubble
Anatomy: Contained within a distinct background shape, right-aligned.
Base Classes: bg-venice-user-msg text-venice-text whitespace-pre-wrap
Sizing & Shape: px-5 py-3 rounded-lg max-w-[80%]
Typography: text-[15px]
B. AI Response Area
Anatomy: No background bubble. Left-aligned, full width of the reading column, paired with an avatar.
Container Classes: flex gap-4 w-full
Text Anatomy: Highly readable, relaxed line height.
Text Classes: text-[15px] leading-relaxed flex flex-col gap-4 text-venice-text
Headers within AI Text: text-lg font-semibold mt-4
Lists within AI Text: list-disc pl-5 flex flex-col gap-3
4. Surfaces (Modals, Menus, and Popovers)
When elements float above the main UI, they must have distinct borders and deep shadows to establish elevation, as our background colors are very similar.
A. Large Modals (e.g., Model Selector)
Backdrop: fixed inset-0 bg-black/20 backdrop-blur-sm z-50
Surface Anatomy: Large border radius, deep shadow, explicit border.
Surface Classes: bg-venice-input rounded-2xl shadow-2xl border border-venice-border
Header/Footer Dividers: border-b border-venice-border or border-t border-venice-border
B. Context Menus / Dropdowns
Surface Anatomy: Tighter border radius, medium shadow.
Surface Classes: absolute z-40 bg-venice-input rounded-xl shadow-lg border border-venice-border py-2
Menu Items: w-full flex items-center gap-3 px-4 py-2 text-sm hover:bg-venice-hover transition-colors text-left
5. Layout Primitives & Sizing Rules
To keep the grid consistent, adhere strictly to these spacing scales:
Standard Padding (Cards/Containers): p-4 (16px)
Dense Padding (Lists/Items): px-3 py-2 (12px horizontal, 8px vertical)
Icon Gaps: gap-2 (8px) for standard icon+text pairings, gap-3 (12px) for larger list items.
Reading Column Width: max-w-3xl (48rem / 768px). Never let text span wider than this, or the user's eye will lose its place on line breaks.
Border Radius Scale:
rounded-md (6px): Small internal elements (micro-buttons).
rounded-lg (8px): Standard interactive elements (inputs, standard buttons, chat bubbles).
rounded-xl (12px): Small floating surfaces (dropdowns).
rounded-2xl (16px): Large floating surfaces (modals).
