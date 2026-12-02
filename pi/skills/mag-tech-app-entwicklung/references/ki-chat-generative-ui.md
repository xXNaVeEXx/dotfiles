# Generative UI im KI-Chat (OpenUI): Grafiken, Dashboard-Karten, Bedienbarkeit in Antworten

Gilt, wenn der KI-Assistent Antworten mit echten UI-Elementen anreichern soll (Diagramme,
Kennzahl-Karten, Folge-Knöpfe, „zum Dashboard hinzufügen“) statt nur Markdown. Hier steht, WO man
im Chat ansetzt, wie OpenUI einzubauen ist, ohne das Paket `domain-ai` an eine Bibliothek zu binden,
wie Zahlen aus der Dashboard-Engine kommen, statt sie vom Modell schreiben zu lassen, und wie ein
Block bedienbar und selbstheilend wird. Umgesetzt unter `apps/besichtigungs-app/src/components/
ki/openui/` (Spiegel `apps/zentrio-app`), Regel: `docs/rules/ki-chat-generative-ui.md`.

## 1. Einbauort im Chat (Fakten, vor dem Bauen selbst nachsehen)
- Renderkette: `AiChatPanel.tsx` (einzige Stelle, die `AiChatMessage` rendert, je Nachricht in
  Provider gehüllt) → `AiChatMessage.tsx` (`antwortAufteilen` trennt Zwischentexte von der
  Antwort; `memo`, erwartet stabile Callbacks) → `AiMessageMarkdown.tsx` (react-markdown +
  remark-gfm + rehype-highlight; `components.code` mit Zweig für Zäune `language-…`). Ein fenced
  Block mit eigener Sprache ist der natürliche Hook für eine Render-Komponente.
- Erweiterungspunkt OHNE Domänen-Kopplung (so gebaut): `packages/domain-ai/src/ui/
  AiChatCodeRendererKontext.tsx` — `AiChatCodeRenderer = (code, { wirdGestreamt }) => ReactNode`,
  `AiChatCodeRendererVerzeichnis = ReadonlyMap<string, AiChatCodeRenderer>` (Schlüssel =
  Zaun-Sprache), `AiChatCodeRendererProvider` + `useAiChatCodeRenderer(sprache)`. Modul-stabiles
  `CodeElement` (kein Remount je Chunk); `wirdGestreamt` kommt aus `AiChatPanel`.
- Sprachklasse am `<code>`-Element: rehype-highlight stellt bei jedem Zaun `hljs VORNE` an →
  `class="hljs language-openui"`; eine unbekannte Sprache wirft nicht, sondern setzt nur eine
  vfile-Message („Cannot highlight as `openui`, it’s not registered“). Die Sprache deshalb als
  eigenes Klassen-Token suchen (`/(?:^|\s)language-([\w-]+)/`), nie mit `^` verankern — sonst fällt
  der Block still auf den Code-Block zurück (so sah es auf dem Test-Cluster aus).
- Bedienbarkeit (Knopf im Block → neue Chat-Nachricht): `packages/domain-ai/src/ui/
  AiChatFortsetzenKontext.tsx` stellt je Nachricht `sendeFrage(text)` des Panels bereit
  (`AiChatFortsetzenProvider wert={sendeFrage}` um `AiChatMessage`; `useAiChatFortsetzen()`).
  `sendeFrage` hat dieselben Sperren wie das Eingabefeld (keine Session, Hintergrundlauf,
  Ladezustand, Guthaben) — die Sende-Logik wird NICHT dupliziert.
- Chat-Nachrichten sind Text (`chatMessages.content`). Ein Programm im Zaun wird als Text
  gespeichert und beim Öffnen neu gerendert → Zahlen werden frisch geladen (Normalisierung bleibt
  gewahrt, keine Zahlen in der DB). Sprechfassung/Titel sind modellgeneriert aus dem Text.
- Montagepunkt der App: `apps/besichtigungs-app/src/components/ki/KiChatVerdrahtung.tsx`
  (umhüllt `AiChatPanel` für `/ai` und den `KiAssistentDock`) — dort
  `useMemo(() => kiOpenUiVerzeichnis(firmaId), [firmaId])` in den Provider; der Renderer muss eine
  modul-stabile Funktion sein (sonst re-rendert jedes memo). `index.ts` des OpenUI-Ordners darf
  KEIN JSX enthalten (Lint `react/display-name` für anonyme JSX-Rückgabe) → `createElement`.
- Alles Bibliotheksspezifische (OpenUI-Renderer, Komponenten, Prompt-Zusatz, Server-Actions) liegt
  in der APP (`src/components/ki/openui/`, `src/lib/ki-lauf/openui-zusatz.ts`), gespiegelt in
  `apps/zentrio-app`; `packages/domain-ai` bekommt nur die Kontexte.
- Deploy-Lage beim Test-Cluster: clusterapp zieht den Test-Bau von `test` (Flux-Bump
  „chore(deploy): bump image tag [flux]“ nach dem Merge); `main` bekommt die Arbeit erst über den
  Freigabe-PR. Vor der Ursachensuche „Feature fehlt auf clusterapp“ prüfen:
  `git merge-base --is-ancestor <merge-sha> origin/test` und ob der Bump danach kam.

## 2. OpenUI (openui.com, Paket `@openuidev/react-lang`) — was man wissen muss
- Pakete: `@openuidev/react-lang` 1.2.0 (`defineComponent`, `createLibrary`, `Renderer`,
  `useIsStreaming`, `useTriggerAction`, Parser) reicht für eigene Komponenten; `@openuidev/react-ui`
  nur für die mitgelieferte Bibliothek. Peer-Deps: zod `^3.25 || ^4`, react; `react-dom` optional.
  Paket hat CJS (`dist/index.cjs`) → in Jest ohne Transform ladbar; Typen unter `dist/index.d.mts`
  (heißen `.d.mts`, nicht `.d.ts`). Kein Gateway nötig. Zod-Import `zod/v4` oder `zod` (v4).
- `defineComponent({name, description, props: z.object(...)})`: Schlüsselreihenfolge = positionale
  Argumente, Pflicht zuerst; `component: ({ props }) => JSX`. Enum-Werte stehen automatisch in der
  Signatur (Katalog im Prompt geschenkt).
- `createLibrary({ id, components })` OHNE `root`, wenn der Einstieg die Anweisung
  `root = Baustein(...)` ist (mit `root: "root"` wirft es `Root component "root" was not found in
  components` — die Wurzel ist eine KOMPONENTE, nicht der Anweisungsname).
- NICHT `library.prompt()` verwenden: Präambel verlangt „Your ENTIRE response must be valid
  openui-lang code“, Inline-Mode redet von CREATE/CHANGE-UI und Fence ```openui-lang, Hoisting-
  Abschnitt ~900 Zeichen — passt nicht zum Hybrid. Stattdessen eigenen Zusatz bauen und die
  Signaturen aus einem reinen Modul (`props.ts`, nur zod) übernehmen;
  `library.toSpec().components[name].signature` ist `Name(` + innere Signatur + `)` (Arrays als
  `werte: {label: string, wert: number}[]`, optional mit `?`) — per Jest-Test gleichhalten. Die
  eigene `signatur(schema)` spiegelt lang-cores `buildSignature` über `schema._zod.def` (zod v4
  Interna: optional/default/nullable → `.innerType`, enum → `.values`/`.entries`, array →
  `.element`, object → `.shape` per `def["shape"]` — ein Bezeichner `shape` triggert die Lint-Regel
  `no-shape-in-symbol-names`).
- Parser: Pflicht-Prop fehlt → Komponente übersprungen; `onError` liefert Fehler (auch
  `severity: "warning"`), `Renderer` hält Fehler bis Stream-Ende zurück; `autoClose` schließt offene
  Aufrufe beim Streamen → eine Komponente kann VOR Stream-Ende mounten → datenladende Komponenten
  mit `useIsStreaming()` sperren; Fehler während des Streams ignorieren.
- Knöpfe, die das Gespräch fortsetzen: in der Komponente `const triggerAction = useTriggerAction()`
  und `triggerAction(nachricht)`; der `Renderer` bekommt `onAction={(e) => fortsetzen?.(e.humanFriendlyMessage)}`.
  Ohne `action`-Argument feuert OpenUI `ContinueConversation` mit `humanFriendlyMessage` = Text.
  Knöpfe während `useIsStreaming()` deaktivieren. `defineFunction`/`defineAction` nur, wenn etwas
  ohne Chat-Reply passieren soll.
- Server-Prompt ohne Client-Code: Schemata in `props.ts` (rein), Client-Renderer in
  `definitionen.tsx` (JSX → `.tsx`), Prompt-Zusatz in `src/lib/ki-lauf/openui-zusatz.ts` (rein,
  importiert `props.ts`).
- Prompt-Regeln: Code-Block Sprache `openui`, `root = Baustein(...)`, positionale Argumente, Strings
  in Anführungszeichen, Optionales am Ende weglassen; ab drei Zahlenwerten gehört eine Grafik in die
  Antwort, mehrere Blöcke sind erlaubt (auch im Wechsel mit Text); bei reinen Textfragen keiner;
  Auswahl/nächste Schritte als Folge-Knöpfe (`FolgeKnopfe`) statt Fragen im Text; 1 Beispiel je
  Baustein; der Block ersetzt nicht den erklärenden Text.

## 3. Zahlen aus der Dashboard-Engine (keine Modell-Zahlen) und Bedienbarkeit
- Optik identisch zum Dashboard: `renderPart(type, data, tile, accentColor, nav, extras)` aus
  `apps/besichtigungs-app/src/components/dashboard/WidgetView.tsx` direkt in der OpenUI-Komponente
  (`extras.texte` aus `useAnsichtTexte()`, `extrasVon(part, texte)` ist exportiert). Karten-Look aus
  `WidgetCard.tsx` (Akzentstreifen `h-1`, Kopf 44 px, Raster `ROW = 84`, `GAP = 16`).
- Vorschau ohne Speichern: `fetchWidgetVorschau(eingabe, firmaId?)` in
  `packages/domain-dashboard/src/actions/widget-data.ts` (Rechte `dashboard.view` +
  `darfQuelleSehen`; `widgetVorschauSchema = saveWidgetSchema.omit({id, pageId})`; Descriptor-
  Berechnung in `loeseWidgetPartsAuf` — `fetchWidgetData` nutzt dieselbe). App-Wrapper in
  `src/app/actions/dashboard.ts`.
- Parameter der Chat-Komponente = Dashboard-Konfiguration (`quelle`, `art`, `kennzahl`, `zeitraum`,
  `status[]`, `zielwert`, `anzahl`, `titel`) — deckungsgleich mit `KiWidgetWunsch` und
  `entwurfAusWunsch` in `src/lib/widget-arten.ts` (rein, Client-sicher); `dashboard-tools.ts`
  re-exportiert beides (dort Server-Actions → NIEMALS in eine Client-Komponente importieren).
- Anlegen aus dem Chat = derselbe Weg wie `create_dashboard_widget`: `entwurfAusWunsch(quelle,
  wunsch)` → `entwurfZuEingabe(quelle, entwurf, pageId)` → `saveWidget(eingabe, firmaId)`; Ziel-
  Dashboard über `fetchDashboardPages(firmaId)` wählen oder `createDashboardPage({title}, firmaId)`
  anlegen; Toast mit `router.push`-Action. State-Reset im Ereignis, nicht im Effekt (Lint
  `react-hooks/set-state-in-effect`).
- Zeitraum-Umschalter in der Karte: State `zeitraumGewaehlt` (undefined = Modellwahl), wirksamer
  Zeitraum in den Wunsch → dieselbe Vorschau-Action mit neuem Zeitraum, KEIN Modell-Aufruf;
  `vergleich` kennt nur Monat/Jahr (`zeitraeumeFuer`), ursprünglicher Zeitraum bleibt im Satz.
  Labels aus `Dashboard.editor.zeitraumWerte`. Klick auf Balken/Kreis: `nav` je Part über
  `buildWidgetLink({source, dimension, bucket, timeRange, firma, savedFilterId, statuses})` aus
  `src/components/dashboard/widget-link.ts` (rein) + `router.push`, Titel `texte.t("zurListe")`.
- Kennzahl-Katalog (Quellen mit `getSourceMeta(q).metrics.length > 0`) gefiltert mit
  `darfQuelleSehen` in den Prompt-Zusatz; Kennzahl-Komponente nur bei
  `ctx.hatBerechtigung("dashboard.view")`; `FolgeKnopfe` braucht kein Recht. Zusatz in
  `ki-antwort.ts` in `laufZusaetze` NACH `fehlendHinweis`, VOR dem Seitenkontext-Zusatz (der muss
  letzter bleiben), und nur wenn `!agent`. Tests, die `zusaetze` exakt vergleichen, mocken
  `@/lib/ki-lauf/openui-zusatz`.
- Selbstheilung eines unlesbaren Blocks: `Renderer onError` → bei Stream-Ende und erstem Fehler
  GENAU EINMAL (Ref-Guard, Entscheidung im Ereignis) die Server-Action `repariereUiBlock({code,
  fehler, bausteine, firmaId})` (`packages/domain-ai/src/actions/ui-block-reparatur.ts`: Recht
  `ai.chat`, zod-Grenzen, lib `src/lib/ui-block-reparatur.ts` mit `getAiModel("zusammenfassung")`,
  `maxTokens 600`, `temperature 0.2`, Verbrauch via `waehleKiAbrechnung().bucheVerbrauch` wie die
  Sprechfassung, wirft wenn kein `root =`-Block) → Renderer mit `key={reparierterCode}` neu
  mounten; sonst Code-Anzeige mit Hinweis. Im E2E scheitert die echte Action ohne Modell →
  `data-reparatur="fehlgeschlagen"` abwarten (Timeout 30 s).
- Query-Key `queryKeys.ki.openuiVorschau(firmaId, eingabe)`; Client-Code importiert
  `dashboardQueryKeys` aus `@monorepo/domain-dashboard/query-keys` (Subpath-Export), NICHT aus dem
  Barrel — der zieht Server-Actions (in Node-Jest „Cannot use import statement outside a module“ von
  @auth/core, in jsdom „TextEncoder is not defined“ von next/cache). Gilt auch für `getSourceMeta`
  (`…/metrics`) und Typen (`…/types`).

## 4. Design-Entscheidungen (mit Begründung)
- Hybrid statt Voll-OpenUI: Antworten bleiben Markdown, Grafik kommt als fenced `openui`-Block
  hinein. Grund: Voll-OpenUI würde Verlauf, Sprechfassung, Titel und Tool-Karten umbauen. Drei
  Bausteine absichtlich: `Diagramm` (Werte aus Werkzeug-Ergebnissen), `KennzahlKarte` (Quelle/
  Kennzahl, lädt live, einziger mit „Zum Dashboard hinzufügen“, nur mit `dashboard.manage`),
  `FolgeKnopfe` (nur Text). Kleine Bibliothek = höhere Trefferquote, kürzerer Prompt.
- Bedienbarkeit ohne zweiten Datenweg: Umschalter und Klicks ändern nur die Parameter derselben
  Vorschau-Action bzw. navigieren auf bestehende Listen — nichts lädt Daten außerhalb der
  Dashboard-Engine. Fragen als Knöpfe statt Formulare (Formulare = eigenes Vorhaben).
- Streaming: Pflicht-Props zuerst, datenrelevante Props pflicht; die Karte lädt gar nicht, solange
  `useIsStreaming()` wahr ist (autoClose).

## 5. Belege und Fallen am Schritt
- **Ein Stub muss die Ausgabeform der echten Kette nachbilden.** Der react-markdown-Stub in
  `packages/domain-ai/__tests__/ui/AiMessageMarkdownCodeRenderer.test.tsx` vergibt für Zäune
  `className: "hljs language-<lang>"` (so wie rehype-highlight) — eine Version mit `language-<lang>`
  allein ließ den anchoring-Fehler grün bleiben. Vor dem Schreiben eines Stubs die echte
  Ausgabeform im Plugin-Quelltext nachsehen (hier `rehype-highlight/lib/index.js`,
  `className.unshift('hljs')`).
- **Deckt nur ein E2E die echte Kette und CI überspringt ihn (Pfadfilter → `e2e skipping` in
  `gh pr checks`), ist das Feature gegen die echte Kette UNGEPRÜFT.** Dann vor dem „fertig“ entweder
  lokal gegen Produktionsbau laufen lassen (`npm run test:e2e:file -- <spec>`) oder im Bericht
  ausdrücklich „gegen echte Kette nicht geprüft“ schreiben; eine Cluster-Meldung der Art „zeigt
  Code statt Grafik“ ist zuerst ein Blick auf die reale Pipeline (Klassenform, Provider-Montage,
  Deploy-Stand), nicht auf den Prompt.
- Jest App: `__tests__/components/ki-openui-props.test.ts` (Signaturen = `toSpec()`),
  `__tests__/lib/ki-lauf/openui-zusatz.test.ts`, `__tests__/components/ki-openui-block.test.tsx`
  (jsdom; `@/lib/query-keys`, `@/hooks/usePermissions`, `@/app/actions/ki` und `@/app/actions/dashboard`
  mocken — echte query-keys laden alle Domain-Pakete; `findAllByTestId` bei mehreren Knöpfen). Der
  Barrel `@monorepo/domain-ai/ui` zieht react-markdown (nur ES-Modul) → in jsdom-App-Tests mit
  echtem React-Kontext mocken (`require("react")` + `createContext`, `useAiChatFortsetzen: () =>
  useContext(Kontext)`), sonst „SyntaxError: Unexpected token 'export'“.
  domain-ai: `__tests__/lib/ui-block-reparatur.test.ts` (mocks `ai`, `../../src/lib/ai-provider`,
  `../../src/lib/ki-abrechnung`), `__tests__/actions/ui-block-reparatur.test.ts` (`requirePermission`,
  `getActiveFirmaId` gemockt; `firmaId` im Schema ist `uuid()` → Testwert als uuid).
- Regex-Falle: ein `/…/g`-Literal, das erst `.test()` und dann `matchAll()` läuft, hat verschobenen
  `lastIndex` → `matchAll` findet nichts. Einmal `text.match(/…/g)` nehmen und je Treffer ersetzen.
- E2E: `/api/ai/chat` per `page.route` attrappieren (Muster `e2e/ai-chat.spec.ts`, Antwort als
  Data-Stream mit Text + `openui`-Zaun; Body via `JSON.stringify`), `data-testid="ki-openui-block"`,
  `ki-diagramm`, `ki-kennzahl-karte`, `ki-folgeknopf` prüfen; Folge-Knopf → `postData` der Route
  aufzeichnen, `expect.poll(() => fragen.length).toBe(2)`.
- Hilfe/Tour: Hilfe-Texte unter `Hilfe2.kiChat.grafiken.*` (de/en/ru; zentrio nur de), danach
  `pnpm run ki:hilfe-texte` in BEIDEN Apps (`hilfe-texte.generated.ts`, Wächter-Test sonst rot);
  Tour-Texte stehen zusätzlich in `Touren.<id>.s<n>` der Sprachdateien (Wächter
  `einfuehrung-tour-texte.test.ts`) — beim Einfügen eines Schritts von hinten verschieben und den
  alten ersten Schlüssel nicht überschreiben.
- Encoding-Prüfung meldet asymmetrische Anführungszeichen (`„…"` mit ASCII-Schluss) in Kommentaren
  — immer `„…“` paarweise — und ASCII-Umschriften in Doku („laedt“, „fuehrte“): Zustände in Prosa
  ausschreiben („lädt“), Bezeichner nur in Backticks.
- Domain-Pakete haben keine eigene ESLint-Konfiguration (`eslint` dort Exit 2) — nur die Apps
  linten; Prüfketten-Skripte, die unter bg_run (zsh) laufen, geben `${PIPESTATUS[0]}` nicht her →
  Exit-Codes ohne Pipe sichern.
- Zentrio-Spiegel: `getSourceMeta` dort aus `@/lib/zentrio-dashboard-labels`; Termine heißen
  „Termine“ statt „Besichtigungstermine“ (Test-Label anpassen). `git apply -3` scheitert an Dateien,
  die im Ziel-Working-Tree schon geändert sind („does not match index“) → von Hand. Das Spiegel-
  Skript kopiert UNTRACKED Dateien gleichen Namens über die zentrio-spezifische Fassung → die
  zentrio-Statusdatei erst NACH dem Spiegeln schreiben.

## 6. Offen / nächster Schritt
- Handtest gegen ein echtes Modell auf dem Test-Cluster (Trefferquote der Block-Auswahl, Zahlen =
  Dashboard, Knopf-Pfad mit echtem `saveWidget`, Korrektur-Pfad mit echtem Modell).
- Formular-Baustein (Eingabe im Block) und Werkzeug `ui_zeigen` nur bei Bedarf; kleine
  Bibliothek ist absichtlich.
