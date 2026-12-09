# Loom walkthrough script (target ~8 minutes)

Speak from the notes, don't read them. Do a real search before you record so the numbers are ready.

**0:00 - What it is (30s).** "This is a weather-aware routing tool for truck drivers. You give it a trip, a departure time and a load weight, and it compares up to three routes by the weather the truck will actually drive into, then recommends one and tells you why."

**0:30 - Input and route generation (1 min).** Fill the form live. Mention load weight matters because of the load rules. Run it. Point out the two loading steps: "I split this into two requests, routes first and weather second, so the loading messages are real and the routes show up on the map before weather finishes."

**1:30 - Checkpoints and ETAs (1 min).** Click a checkpoint. "Checkpoints are placed along the real route geometry at the interval I picked. The ETA comes from the routing API's segment durations, so the truck reaches mile 150 at a different time than mile 50, and the weather I read is for that hour, not for departure time."

**2:30 - Risk calculation (1.5 min).** Show the popup reason. Walk through the thresholds: worst of wind, rain and snow, then the load rules can only raise it. Mention the overlap decision: "The PDF's ranges overlap at the edges. I used the higher level, so 0.25 in/hr of rain is High." Mention the tests for 25/35/45/55 mph and 30,000/40,000 lb.

**4:00 - Recommendation (1.5 min).** Point at the cards, then the explanation text. "It's a strict priority order, not a weighted score: Severe miles, High miles, average risk, then time. The explanation is generated from the real numbers: it finds the first criterion where the winner beats the runner-up." Select another route to show its 'why not' note. Be upfront about the known edge: No Travel miles aren't their own criterion in the spec, so there's a warning in the UI if the pick still has some.

**5:30 - Map, heatmap and slider (1.5 min).** Select different routes. Drag the slider. "All 49 hours of weather came back with the assessment, so dragging only restyles the circles. Nothing hits the network." Explain: markers = risk at ETA, shading = forecast at the selected hour. Change checkpoint interval and re-run if time allows.

**7:00 - Architecture and code quality (1 min).** Show `backend/api/services`: risk, checkpoints, recommendation are pure functions with tests; views only validate and map errors. On the frontend show `useRoutePlanner` and the imperative Leaflet layers: "I keep the hot paths out of React renders."

**8:00 - Deployment and limits (30s).** Vercel frontend, Render backend, env vars, CORS. Close with honest limits: car routing profile instead of a truck profile, free-tier cold start, forecast window of about two weeks.
