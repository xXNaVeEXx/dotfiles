# Generative UI im KI-Chat (OpenUI): Grafiken und Dashboard-Karten in Antworten

Gilt, wenn der KI-Assistent Antworten mit echten UI-Elementen anreichern soll (Diagramme,
Kennzahl-Karten, „zum Dashboard hinzufügen“) statt nur Markdown. Hier steht, WO man im Chat
ansetzt, wie OpenUI einzubauen ist, ohne das Paket `domain-ai` an eine Bibliothek zu binden,
und wie Zahlen aus der Dashboard-Engine kommen, statt sie vom Modell schreiben zu lassen.

## 1. Einbauort im Chat (Fakten, vor dem Bauen selbst nachsehen)
- Renderkette: `AiChatPanel.tsx` (einzige Stelle, die `AiChatMessage` rendert, je Nachricht in
  einen Provider gehüllt) → `AiChatMessage.tsx` (`antwortAufteilen` trennt Zwischentexte von der
  Antwort; `memo`, erwartet stabile Callbacks) → `AiMessageMarkdown.tsx` (react-markdown +
  remark-gfm + rehype-highlight; `components.code` mit Zweig für Zäune `language-…` →
  `CodeBlock`). Ein fenced Block mit eigener Sprache ist der natürliche Hook für eine
  Render-Komponente; „noch offen“ ableiten: Zaun am Ende des Inhalts ohne schließenden Zaun.
- Chat-Nachrichten sind Text (`chatMessages.content`). Ein Programm im Zaun wird als Text
  gespeichert und beim Öffnen neu gerendert → Zahlen werden frisch geladen (Normalisierung
  bleibt gewahrt, keine Zahlen in der DB). Sprechfassung/Titel sind modellgeneriert aus dem
  Text — ein Block stört dort nicht.
- Erweiterungspunkt OHNE Domänen-Kopplung: in `domain-ai` einen React-Kontext definieren
  (Muster wie `AiFeldUebernahmeProvider` in `AiFeldVorschlagKarte.tsx` und
  `AiFreigabeKarte.tsx`: `createContext` im Paket, Provider je Nachricht im Panel, Wert von der
  App injiziert). Beispiel: `AiChatCodeRenderer = (sprache, code, istOffen) => ReactNode | null`;
  liefert `null`, fällt der Zaun an `CodeBlock` zurück. Die App stellt den Renderer in
  `apps/besichtigungs-app/src/components/ki/KiChatVerdrahtung.tsx` bereit — das ist der EINE
  Montagepunkt, der `AiChatPanel` für `/ai` und den `KiAssistentDock` umhüllt; der Wert muss
  eine modul-stabile Funktion sein (sonst re-rendert jedes memo).
- Alles Bibliotheksspezifische (OpenUI-Renderer, Komponenten, Prompt-Zusatz, Server-Actions)
  liegt in der APP (`src/components/ki/…`, `src/lib/ki-lauf/…`), gespiegelt in
  `apps/zentrio-app`; `packages/domain-ai` bekommt nur den Kontext. Grund: OpenUI-Abhängigkeit
  bleibt aus dem geteilten Paket heraus, und die Dashboard-Renderer (App-Ebene) sind direkt
  nutzbar.

## 2. OpenUI (thesysdev/openui) — was man wissen muss
- Pakete: `@openuidev/react-lang` (Laufzeit: `defineComponent`, `createLibrary`, `Renderer`,
  Parser) reicht für eigene Komponenten; `@openuidev/react-ui` nur für die mitgelieferte
  Bibliothek (braucht `zustand`, `react-headless`, Styles-Import). Peer-Deps von react-lang:
  zod `^3.25 || ^4`, react; `react-dom`/`react-native`/MCP-SDK sind optional. Zod-Import
  `zod/v4`. Der Bezahl-Gateway ist NICHT nötig — Sprache + Renderer laufen lokal.
- `defineComponent({name, description, props: z.object(...)})`: Schlüsselreihenfolge =
  positionale Argumente, Pflicht zuerst; `description` landet in der Prompt-Signatur;
  `component: ({props, renderNode}) => JSX`; `Enum`-Werte erscheinen automatisch in der
  Signatur (Katalog im Prompt geschenkt). Nesting über `z.array(Kind.ref)`.
- `createLibrary({root, components, componentGroups, …})`; `library.prompt({preamble,
  additionalRules, examples})` liefert den Prompt-Text. Abgeleitete Library einmal auf
  Modul-Ebene (`library.extend` bei jedem Render → Parser startet neu).
- `root` muss NICHT die konfigurierte Wurzel sein: „The entry is the statement named `root`.
  Its value must be a component“ — also `root = Diagramm(...)` oder `root = KennzahlKarte(...)`
  in demselben Block; die Wurzel der Library ist nur der Fallback (mit `no-root`-Warnung).
  Mehrere Grafiken = mehrere Zäune (je Programm eine Wurzel), nicht ein Programm mit mehreren.
- Parser ist tolerant: Pflicht-Prop fehlt → Komponente übersprungen (`missing-required`), falsche
  optionale Werte fallen weg, `severity: "warning"` stoppt das Rendering nicht; `Renderer`
  hält Fehler bis zum Stream-Ende zurück. `onError` für Diagnose, `onParseResult` für das
  geparste Programm (nicht nötig, wenn die Komponente ihre Props selbst kennt).
- `Query("name", args)`/`toolProvider` nur nutzen, wenn Daten als Binding im Programm stehen
  sollen; eine Server-Action aus der Komponente heraus ist einfacher, typsicher und an der
  Grenze mit Zod validiert — das Modell schreibt dann NUR Parameter, nie Zahlen.
- Server-Prompt ohne Client-Code: Schemata/Namen/Beschreibungen in einem isomorphen Modul
  halten (`const XDef = {name, description, props}`), daraus client-seitig
  `defineComponent({...XDef, component})` und server-seitig eine Prompt-Library ohne Renderer.
  Grund: `use client`-Module (useRouter, next-intl) im Routen-Handler zu importieren, nur um
  `.prompt()` aufzurufen, zieht Client-Graphen in den Server-Bau.
- Prompt-Regeln: kleine Library (wenige, klar benannte Komponenten), flache Schemas, 1–2
  Beispiele in `examples`, Gruppen-`notes` („Diagramm für Werte aus Werkzeug-Ergebnissen,
  KennzahlKarte für Dashboard-Kennzahlen, sonst Markdown“), und: der Block ersetzt nicht den
  erklärenden Text (1–3 Sätze darum).

## 3. Zahlen aus der Dashboard-Engine (keine Modell-Zahlen)
- Optik identisch zum Dashboard: `WidgetView({descriptor, interactive, firma})` bzw.
  `renderPart(type, data, tile, accentColor, nav, extras)` aus
  `apps/besichtigungs-app/src/components/dashboard/WidgetView.tsx` direkt in der OpenUI-
  Komponente verwenden (`interactive={false}`, kein Navigieren aus dem Chat).
- Vorschau ohne Speichern: `fetchWidgetData(widgetId)` liest ein GESPEICHERTES Widget. Für den
  Chat die Descriptor-Berechnung aus `fetchWidgetData` in eine Funktion
  `descriptorFuerKonfiguration(w, firmaId, session)` ziehen und eine Action
  `fetchWidgetVorschau(eingabe)` darüber stülpen (Rechte: `dashboard.view` + `darfQuelleSehen`
  der Quelle; Fehler als `actionError` mit Klartext — die Komponente zeigt ihn).
- Parameter der Chat-Komponente = Dashboard-Konfiguration: `quelle` (`WIDGET_SOURCES`),
  `art` (`WIDGET_ART_KEYS`, kuratierte Grafik-Teilmenge), `kennzahl`, `zeitraum`
  (`WIDGET_TIME_RANGES`), `status[]`, `ziel`, `anzahl`, `titel` — deckungsgleich mit
  `KiWidgetWunsch` in `src/lib/ai-tools/dashboard-tools.ts`.
- Anlegen aus dem Chat = derselbe Weg wie `create_dashboard_widget`:
  `entwurfAusWunsch(quelle, wunsch)` → `entwurfZuEingabe(quelle, entwurf, pageId)` →
  `saveWidget(eingabe, firmaId)`; Ziel-Dashboard über `fetchDashboardPages(firmaId)` zur
  Auswahl stellen oder `createDashboardPage({title}, firmaId)` anlegen, Link `/dashboard/<id>`.
- Kennzahl-Katalog (Quellen → Kennzahl-Schlüssel mit Label) kompakt in den Prompt-Zusatz
  schreiben, je nach `ctx.hatBerechtigung("dashboard.view")` die Kennzahl-Komponente dazu
  oder weglassen — spart den `list_dashboard_widget_arten`-Aufruf (Runden sind teurer als
  gecachte Prompt-Zeilen). Zusatz in `bereiteVor` über `zusaetze` anhängen, VOR dem
  Seitenkontext-Zusatz (der muss letzter bleiben, Cache-Präfix).

## 4. Design-Entscheidungen (mit Begründung)
- Hybrid statt Voll-OpenUI: Antworten bleiben Markdown, Grafik kommt als fenced
  `openui`-Block hinein. Grund: Voll-OpenUI würde Verlauf, Sprechfassung, Titel und Tool-Karten
  umbauen. Freie Diagramme (`Diagramm` mit Werteliste aus Werkzeug-Ergebnissen) und
  dashboard-gestützte Karten (`KennzahlKarte`) sind zwei getrennte Bausteine — nur Letztere
  bekommen „zum Dashboard hinzufügen“, weil nur sie eine Quelle/Kennzahl hinter sich haben.
- Streaming: Pflicht-Props zuerst, datenrelevante Props pflicht; optionale Props können während
  des Streams nachziehen → ein Fetch je Prop-Änderung ist akzeptabel (höchstens einer mehr).

## 5. Belege
- Jest: Hook in `AiMessageMarkdown` (Zaun-Sprache → Renderer aufgerufen, sonst `CodeBlock`,
  offener Zaun → `istOffen`), Prompt-Zusatz (Signaturen, Regeln, Katalog nur erlaubter Quellen),
  Komponente mit gemockter Action (rendert Vorschau + Knopf, Klick → `saveWidget` mit Eingabe),
  Vorschau-Action (Paket-Test). Paket-Tests im Paket, nicht über Root-jest.
- E2E: `/api/ai/chat` per `page.route` attrappieren (Muster in `e2e/ai-chat.spec.ts`, Antwort
  als Data-Stream mit Text + `openui`-Zaun), dann Block sichtbar und Knopf legt ein Widget an.
