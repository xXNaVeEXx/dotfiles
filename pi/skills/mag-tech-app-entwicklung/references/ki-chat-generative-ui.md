# Generative UI im KI-Chat (OpenUI): Grafiken und Dashboard-Karten in Antworten

Gilt, wenn der KI-Assistent Antworten mit echten UI-Elementen anreichern soll (Diagramme,
Kennzahl-Karten, „zum Dashboard hinzufügen“) statt nur Markdown. Hier steht, WO man im Chat
ansetzt, wie OpenUI einzubauen ist, ohne das Paket `domain-ai` an eine Bibliothek zu binden,
und wie Zahlen aus der Dashboard-Engine kommen, statt sie vom Modell schreiben zu lassen.
Umgesetzt ist das unter `apps/besichtigungs-app/src/components/ki/openui/` (Spiegel
`apps/zentrio-app`), Regel: `docs/rules/ki-chat-generative-ui.md`.

## 1. Einbauort im Chat (Fakten, vor dem Bauen selbst nachsehen)
- Renderkette: `AiChatPanel.tsx` (einzige Stelle, die `AiChatMessage` rendert, je Nachricht in
  einen Provider gehüllt) → `AiChatMessage.tsx` (`antwortAufteilen` trennt Zwischentexte von der
  Antwort; `memo`, erwartet stabile Callbacks) → `AiMessageMarkdown.tsx` (react-markdown +
  remark-gfm + rehype-highlight; `components.code` mit Zweig für Zäune `language-…` →
  `CodeBlock`). Ein fenced Block mit eigener Sprache ist der natürliche Hook für eine
  Render-Komponente.
- Erweiterungspunkt OHNE Domänen-Kopplung (so gebaut): `packages/domain-ai/src/ui/
  AiChatCodeRendererKontext.tsx` — `AiChatCodeRenderer = (code, { wirdGestreamt }) =>
  ReactNode`, `AiChatCodeRendererVerzeichnis = ReadonlyMap<string, AiChatCodeRenderer>`
  (Schlüssel = Zaun-Sprache), `AiChatCodeRendererProvider` + `useAiChatCodeRenderer(sprache)`.
  `AiMessageMarkdown` hat ein Modul-`CodeElement` (stabiler Typ, kein Remount je Chunk), reicht
  `wirdGestreamt` von `AiChatPanel` (`isLoading && idx === lastAssistantIdx && role ===
  "assistant"`) über `AiChatMessage` durch. Kein Renderer für die Sprache → `CodeBlock` wie zuvor.
- Chat-Nachrichten sind Text (`chatMessages.content`). Ein Programm im Zaun wird als Text
  gespeichert und beim Öffnen neu gerendert → Zahlen werden frisch geladen (Normalisierung
  bleibt gewahrt, keine Zahlen in der DB). Sprechfassung/Titel sind modellgeneriert aus dem
  Text — ein Block stört dort nicht.
- Montagepunkt der App: `apps/besichtigungs-app/src/components/ki/KiChatVerdrahtung.tsx`
  (umhüllt `AiChatPanel` für `/ai` und den `KiAssistentDock`) — dort
  `useMemo(() => kiOpenUiVerzeichnis(firmaId), [firmaId])` in den Provider; der Renderer muss
  eine modul-stabile Funktion sein (sonst re-rendert jedes memo). `index.ts` des OpenUI-Ordners
  darf KEIN JSX enthalten (Lint `react/display-name` für anonyme JSX-Rückgabe) → `createElement`.
- Alles Bibliotheksspezifische (OpenUI-Renderer, Komponenten, Prompt-Zusatz, Server-Actions)
  liegt in der APP (`src/components/ki/openui/`, `src/lib/ki-lauf/openui-zusatz.ts`), gespiegelt
  in `apps/zentrio-app`; `packages/domain-ai` bekommt nur den Kontext.

## 2. OpenUI (openui.com, Paket `@openuidev/react-lang`) — was man wissen muss
- Pakete: `@openuidev/react-lang` 1.2.0 (Laufzeit: `defineComponent`, `createLibrary`, `Renderer`,
  `useIsStreaming`, Parser) reicht für eigene Komponenten; `@openuidev/react-ui` nur für die
  mitgelieferte Bibliothek. Peer-Deps: zod `^3.25 || ^4`, react; `react-dom` optional. Paket
  hat CJS (`dist/index.cjs`) → in Jest ohne Transform ladbar; Typen unter `dist/index.d.mts`.
  Kein Gateway nötig — Sprache + Renderer laufen lokal. Zod-Import `zod/v4` oder `zod` (v4).
- `defineComponent({name, description, props: z.object(...)})`: Schlüsselreihenfolge =
  positionale Argumente, Pflicht zuerst; `component: ({ props }) => JSX`. Enum-Werte stehen
  automatisch in der Signatur (Katalog im Prompt geschenkt).
- `createLibrary({ id, components })` OHNE `root`, wenn der Einstieg die Anweisung
  `root = Baustein(...)` ist (mit `root: "root"` wirft es `Root component "root" was not found
  in components` — die Wurzel ist eine KOMPONENTE, nicht der Anweisungsname).
- NICHT `library.prompt()` verwenden: Die Präambel verlangt „Your ENTIRE response must be valid
  openui-lang code“, der Inline-Mode-Abschnitt redet von CREATE/CHANGE-UI und Fence
  ```openui-lang, Hoisting-Abschnitt ~900 Zeichen — alles passt nicht zum Hybrid. Stattdessen
  eigenen Zusatz bauen und die Signaturen aus einem reinen Modul (`props.ts`, nur zod) übernehmen;
  `library.toSpec().components[name].signature` ist `Name(` + innere Signatur + `)` (Arrays als
  `werte: {label: string, wert: number}[]`, optional mit `?`) — per Jest-Test gleichhalten.
- Parser: Pflicht-Prop fehlt → Komponente übersprungen; `onError` liefert Fehler (auch
  `severity: "warning"`), `Renderer` hält Fehler bis Stream-Ende zurück; `autoClose` schließt
  offene Aufrufe beim Streamen → eine Komponente kann VOR Stream-Ende mounten → datenladende
  Komponenten mit `useIsStreaming()` sperren.
- Server-Prompt ohne Client-Code: Schemata in `props.ts` (rein), Client-Renderer in
  `definitionen.tsx` („use client“ nicht nötig, aber JSX → Datei `.tsx`), Prompt-Zusatz in
  `src/lib/ki-lauf/openui-zusatz.ts` (rein, importiert `props.ts`).
- Prompt-Regeln: EIN Code-Block Sprache `openui`, `root = Baustein(...)`, positionale Argumente,
  Strings in Anführungszeichen, Optionales am Ende weglassen, höchstens ein Block, keiner bei
  Textfragen; 1–2 Beispiele; der Block ersetzt nicht den erklärenden Text.

## 3. Zahlen aus der Dashboard-Engine (keine Modell-Zahlen)
- Optik identisch zum Dashboard: `renderPart(type, data, tile, accentColor, nav, extras)` aus
  `apps/besichtigungs-app/src/components/dashboard/WidgetView.tsx` direkt in der OpenUI-
  Komponente (kein `nav`, `extras.texte` aus `useAnsichtTexte()`, `extrasVon(part, texte)` ist
  exportiert). Karten-Look aus `WidgetCard.tsx` (Akzentstreifen `h-1`, Kopf 44 px, Raster
  `ROW = 84`, `GAP = 16`).
- Vorschau ohne Speichern: `fetchWidgetVorschau(eingabe, firmaId?)` in
  `packages/domain-dashboard/src/actions/widget-data.ts` (Rechte `dashboard.view` +
  `darfQuelleSehen`; `widgetVorschauSchema = saveWidgetSchema.omit({id, pageId})`; Descriptor-
  Berechnung in `loeseWidgetPartsAuf` — `fetchWidgetData` nutzt dieselbe, Resolve-Argumente
  damit identisch). App-Wrapper in `src/app/actions/dashboard.ts`.
- Parameter der Chat-Komponente = Dashboard-Konfiguration: `quelle`, `art`, `kennzahl`,
  `zeitraum`, `status[]`, `zielwert`, `anzahl`, `titel` — deckungsgleich mit `KiWidgetWunsch`
  und `entwurfAusWunsch`, die in `src/lib/widget-arten.ts` liegen (rein, Client-sicher);
  `src/lib/ai-tools/dashboard-tools.ts` re-exportiert beides (dort Server-Actions → NIEMALS in
  eine Client-Komponente importieren).
- Anlegen aus dem Chat = derselbe Weg wie `create_dashboard_widget`:
  `entwurfAusWunsch(quelle, wunsch)` → `entwurfZuEingabe(quelle, entwurf, pageId)` →
  `saveWidget(eingabe, firmaId)`; Ziel-Dashboard über `fetchDashboardPages(firmaId)` zur
  Auswahl stellen oder `createDashboardPage({title}, firmaId)` anlegen, Link `/dashboard/<id>`;
  Toast mit `router.push`-Action. State-Reset im Ereignis, nicht im Effekt (Lint
  `react-hooks/set-state-in-effect`).
- Kennzahl-Katalog (Quellen mit `getSourceMeta(q).metrics.length > 0`) gefiltert mit
  `darfQuelleSehen` in den Prompt-Zusatz; Kennzahl-Komponente nur bei
  `ctx.hatBerechtigung("dashboard.view")`. Zusatz in `ki-antwort.ts` in `laufZusaetze` NACH
  `fehlendHinweis`, VOR dem Seitenkontext-Zusatz (der muss letzter bleiben), und nur wenn
  `!agent` (Agenten bekommen ihn nicht). Tests, die `zusaetze` exakt vergleichen, mocken
  `@/lib/ki-lauf/openui-zusatz`.
- Query-Key `queryKeys.ki.openuiVorschau(firmaId, eingabe)`; Client-Code importiert
  `dashboardQueryKeys` aus `@monorepo/domain-dashboard/query-keys` (Subpath-Export), NICHT aus
  dem Barrel — der zieht Server-Actions (in Node-Jest „Cannot use import statement outside a
  module“ von @auth/core, in jsdom „TextEncoder is not defined“ von next/cache). Gilt auch für
  `getSourceMeta` (`…/metrics`) und Typen (`…/types`).

## 4. Design-Entscheidungen (mit Begründung)
- Hybrid statt Voll-OpenUI: Antworten bleiben Markdown, Grafik kommt als fenced `openui`-Block
  hinein. Grund: Voll-OpenUI würde Verlauf, Sprechfassung, Titel und Tool-Karten umbauen. Freie
  Diagramme (`Diagramm` mit Werteliste aus Werkzeug-Ergebnissen) und dashboard-gestützte Karten
  (`KennzahlKarte`) sind zwei getrennte Bausteine — nur Letztere bekommen „Zum Dashboard
  hinzufügen“ (nur mit `dashboard.manage`), weil nur sie eine Quelle/Kennzahl hinter sich haben.
- Streaming: Pflicht-Props zuerst, datenrelevante Props pflicht; die Karte lädt gar nicht, solange
  `useIsStreaming()` wahr ist (autoClose), sonst ein Fetch je Prop-Änderung.

## 5. Belege
- Jest: `packages/domain-ai/__tests__/ui/AiMessageMarkdownCodeRenderer.test.tsx` (react-markdown
  ist nur ES-Modul → in Tests stubben; der Stub bekommt den Text als `children`, nicht `content`),
  `packages/domain-dashboard/__tests__/actions/widget-vorschau.test.ts`,
  `__tests__/components/ki-openui-props.test.ts` (Signaturen = `toSpec()`),
  `__tests__/lib/ki-lauf/openui-zusatz.test.ts`, `__tests__/components/ki-openui-block.test.tsx`
  (jsdom; `@/lib/query-keys` und `@/hooks/usePermissions` mocken — echte query-keys laden alle
  Domain-Pakete).
- E2E: `/api/ai/chat` per `page.route` attrappieren (Muster `e2e/ai-chat.spec.ts`, Antwort als
  Data-Stream mit Text + `openui`-Zaun; Body via `JSON.stringify`), dann `data-testid
  ="ki-openui-block"`, `ki-diagramm`, `ki-kennzahl-karte` prüfen; kaputter Block →
  `data-fehlerhaft="true"` + Code sichtbar.
- Encoding-Prüfung meldet asymmetrische Anführungszeichen (`„…"` mit ASCII-Schluss) in
  Kommentaren — immer `„…“` paarweise.
- Zentrio-Spiegel: `getSourceMeta` dort aus `@/lib/zentrio-dashboard-labels`; Termine heißen
  „Termine“ statt „Besichtigungstermine“ (Test-Label anpassen). `git apply -3` scheitert an
  Dateien, die im Ziel-Working-Tree schon geändert sind („does not match index“) → von Hand.

## 6. Offen / nächster Schritt
- Handtest gegen ein echtes Modell auf clusterapp (Trefferquote der Block-Auswahl, Zahlen =
  Dashboard, Knopf-Pfad mit echtem `saveWidget`).
- Mehr Bausteine (z. B. Tabelle mit Sortierung, Zeitstrahl) nur bei Bedarf — kleine Bibliothek
  ist absichtlich.
