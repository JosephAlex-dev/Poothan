// ============================================================
// POOTHAN — Mock Data
// ⚠️  DEMO ONLY — NOT real ML model output.
// Keep all placeholder prediction values in this file.
// Replace with real API calls when backend is ready.
// ============================================================

import type { AnalysisResult, HistoryEntry, LearnArticle } from '../../types'

// Simulated async delay to mirror real API behaviour
export const mockDelay = (ms = 1200) => new Promise(r => setTimeout(r, ms))

// ---- Analysis Stage Labels ----
export const ANALYSIS_STAGES = [
  { id: 'image',    label: 'Checking your image' },
  { id: 'data',     label: 'Reading available data' },
  { id: 'identify', label: 'Understanding food condition' },
  { id: 'estimate', label: 'Preparing shelf-life estimate' },
]

// ---- Demo Analysis Results ----
// These values are UI demonstrations only.
// They do NOT represent the output of a trained model.

export const MOCK_RESULT_BANANA: AnalysisResult = {
  id: 'mock-001',
  timestamp: new Date().toISOString(),
  foodType: 'Banana',
  foodTypeConfidence: 0.91,
  freshnessStage: 'fresh',
  freshnessScore: 0.78,
  estimatedShelfLife: { minDays: 4, maxDays: 6, unit: 'days', isEstimate: true },
  confidence: 87,
  confidenceLevel: 'moderate',
  inputSources: ['image'],
  analysisMode: 'image-only',
  visualFactors: {
    colorCondition: 'No significant discoloration detected.',
    textureCondition: 'Surface appears smooth with minor natural markings.',
    surfaceCondition: 'No visible mould or deep bruising observed.',
    overallVisualNote: 'Overall visual appearance is consistent with a fresh state.',
  },
  predictedFactors: [
    { name: 'Visible condition', value: 'Fresh', status: 'positive', note: 'No strong visible signs of advanced spoilage were detected.' },
    { name: 'Colour', value: 'Yellow', status: 'positive', note: 'Colour appears typical for this stage of ripeness.' },
    { name: 'Surface integrity', value: 'Good', status: 'positive' },
  ],
  summaryExplanation: 'Your banana still looks fresh.',
  detailedExplanation:
    'Based on the image provided, it appears to have around 4–6 days of usable freshness remaining. The visual condition looks good, with no strong signs of spoilage visible.',
  whyThisResult: [
    'No strong visible signs of advanced spoilage were detected.',
    'Colour appears consistent with a fresh ripeness stage.',
    'No environmental or storage data was provided, so the estimate is based entirely on visual information.',
  ],
  limitations: [
    'This estimate is based only on visual information. Providing storage or environmental data can help refine it.',
    'Visual assessment has inherent limits — internal condition cannot be determined from an image alone.',
    'The estimate is a range, not a guaranteed shelf life.',
  ],
  recommendation:
    'Your food appears to be in good condition. Continue storing it under suitable conditions and consider using it within the estimated freshness window.',
  modelVersion: undefined,   // No model connected yet
  backendVersion: undefined,
  isMockData: true,          // ← Always true for demo data
}

export const MOCK_RESULT_TOMATO: AnalysisResult = {
  id: 'mock-002',
  timestamp: new Date(Date.now() - 86400000).toISOString(),
  foodType: 'Tomato',
  foodTypeConfidence: 0.88,
  freshnessStage: 'semi-fresh',
  freshnessScore: 0.51,
  estimatedShelfLife: { minDays: 2, maxDays: 4, unit: 'days', isEstimate: true },
  confidence: 78,
  confidenceLevel: 'moderate',
  inputSources: ['image', 'data'],
  analysisMode: 'multimodal',
  environmentalFactors: {
    temperature: { value: 24, unit: 'C', note: 'The recorded temperature may affect how quickly the food changes.' },
    humidity: { value: 68, unit: '%', note: 'Humidity can influence food quality during storage.' },
    storageDuration: { value: 3, unit: 'days', note: 'The amount of time in storage is considered in the analysis.' },
  },
  predictedFactors: [
    { name: 'Temperature', value: 24, unit: '°C', status: 'neutral', note: 'The recorded temperature may affect how quickly the food changes.' },
    { name: 'Humidity', value: '68%', status: 'positive', note: 'Humidity is within a suitable range.' },
    { name: 'Storage duration', value: '3 days', status: 'neutral', note: 'Some time in storage has been factored in.' },
    { name: 'Visible condition', value: 'Semi-fresh', status: 'neutral', note: 'Some early signs of aging are visible.' },
  ],
  summaryExplanation: 'Your tomato is beginning to show signs of ageing.',
  detailedExplanation:
    'It may still be usable, but its remaining freshness appears more limited. Based on the image and the storage information provided, it appears to have around 2–4 days of usable freshness remaining.',
  whyThisResult: [
    'Some early signs of aging are visible in the image.',
    'The recorded storage temperature may be contributing to a faster rate of change.',
    'The amount of time already spent in storage has been considered.',
  ],
  limitations: [
    'Combining image and data provides a more complete picture, but the estimate is still a range.',
    'Internal condition cannot be determined from visual analysis alone.',
    'Environmental thresholds used are indicative — not derived from validated food-science data at this stage.',
  ],
  recommendation:
    'Your food may still be usable but its freshness is more limited. Consider using it soon and checking its condition before use.',
  isMockData: true,
}

// ---- Demo History Records ----
export const MOCK_HISTORY: HistoryEntry[] = [
  {
    id: 'hist-001',
    timestamp: new Date().toISOString(),
    foodType: 'Banana',
    freshnessStage: 'fresh',
    estimatedShelfLife: { minDays: 4, maxDays: 6, unit: 'days', isEstimate: true },
    inputMode: 'image-only',
    isMockData: true,
  },
  {
    id: 'hist-002',
    timestamp: new Date().toISOString(),
    foodType: 'Tomato',
    freshnessStage: 'semi-fresh',
    estimatedShelfLife: { minDays: 2, maxDays: 4, unit: 'days', isEstimate: true },
    inputMode: 'multimodal',
    isMockData: true,
  },
  {
    id: 'hist-003',
    timestamp: new Date(Date.now() - 86400000).toISOString(),
    foodType: 'Orange',
    freshnessStage: 'fresh',
    estimatedShelfLife: { minDays: 7, maxDays: 10, unit: 'days', isEstimate: true },
    inputMode: 'image-only',
    isMockData: true,
  },
  {
    id: 'hist-004',
    timestamp: new Date(Date.now() - 86400000).toISOString(),
    foodType: 'Apple',
    freshnessStage: 'fresh',
    estimatedShelfLife: { minDays: 10, maxDays: 14, unit: 'days', isEstimate: true },
    inputMode: 'multimodal',
    isMockData: true,
  },
]

// ---- Learning Articles ----
export const LEARN_ARTICLES: LearnArticle[] = [
  {
    id: 'what-is-shelf-life',
    title: 'What is shelf life?',
    summary: 'Shelf life describes the period during which food remains safe to use and retains its intended quality.',
    category: 'shelf-life',
    readTimeMinutes: 3,
    content: `Shelf life is the length of time a food product remains safe to consume and maintains its intended quality — in terms of taste, texture, appearance, and nutritional value.

It is influenced by many factors: the type of food, how it was grown or produced, how it has been handled, and the conditions under which it is stored.

Shelf life is not the same as "use by" or "best before" dates on packaged products. Those dates are set by manufacturers under controlled conditions. Fresh produce like fruits and vegetables do not carry those labels, and their remaining freshness depends on conditions that can vary significantly.

Understanding shelf life helps reduce food waste, plan meals better, and make informed decisions about when to use or discard food.`,
  },
  {
    id: 'what-affects-freshness',
    title: 'What affects food freshness?',
    summary: 'Multiple factors — temperature, humidity, handling, and time — interact to determine how quickly food changes after harvest.',
    category: 'freshness',
    readTimeMinutes: 4,
    content: `Food freshness is not determined by a single factor. It results from the interaction of many variables:

**Temperature** is one of the most significant. Higher temperatures generally accelerate biological and chemical changes in food, including ripening and decomposition. Lower temperatures slow these processes, which is why refrigeration extends shelf life.

**Humidity** affects how quickly food loses moisture (and becomes dry or shrivelled) or gains moisture (and becomes susceptible to mould). The ideal humidity varies significantly by food type.

**Time** is unavoidable. All fresh produce changes continuously after harvest. The question is not whether it will change, but how quickly.

**Handling** matters too. Physical damage from bruising, cutting, or rough treatment accelerates deterioration by creating entry points for microorganisms and triggering oxidation at damaged surfaces.

**Light exposure** can degrade certain nutrients and trigger ripening responses in some produce.

**Ethylene gas** produced by some fruits (such as bananas and apples) can accelerate ripening in nearby produce.

Understanding these interactions helps make better storage decisions.`,
  },
  {
    id: 'temperature-and-shelf-life',
    title: 'How temperature affects shelf life',
    summary: 'Temperature is one of the most controllable factors in extending or reducing food freshness.',
    category: 'storage',
    readTimeMinutes: 3,
    content: `Temperature has a profound effect on the rate of biological and chemical changes in fresh food.

As a general principle, higher temperatures accelerate microbial growth, enzymatic activity, and oxidation — all of which contribute to food deterioration. Lower temperatures slow these processes.

This is why cold storage is so widely used. A vegetable that might last two or three days at room temperature might last a week or more when properly refrigerated.

However, not all produce benefits equally from cold storage. Some tropical fruits, for example, can suffer damage at temperatures that would be beneficial for temperate produce — a phenomenon sometimes called "chilling injury."

When estimating shelf life, knowing the storage temperature provides meaningful additional context, especially when combined with other information like storage duration and humidity.`,
  },
  {
    id: 'humidity-and-food-quality',
    title: 'How humidity affects food quality',
    summary: 'The right humidity slows deterioration; too much or too little can accelerate it in different ways.',
    category: 'storage',
    readTimeMinutes: 3,
    content: `Humidity — the amount of water vapour in the surrounding air — affects fresh produce in two distinct ways.

**Too little humidity** causes produce to lose moisture, resulting in wilting, shrivelling, or a loss of desirable texture. Leafy greens are particularly sensitive to low humidity.

**Too much humidity** creates conditions favourable to mould and bacterial growth, particularly if the produce has any surface damage or high natural moisture content.

Different types of produce have different optimal humidity ranges. Root vegetables generally prefer higher humidity than soft fruits.

In home storage, refrigerator drawers that allow humidity adjustment (sometimes labelled "crisper drawers") exist precisely to manage this variable for different food types.

When environmental data is available, humidity is one of the factors that can help refine a shelf-life estimate.`,
  },
  {
    id: 'visual-signs-of-deterioration',
    title: 'Visual signs of food deterioration',
    summary: 'Colour changes, texture shifts, and surface changes can provide early indicators of reduced freshness.',
    category: 'freshness',
    readTimeMinutes: 4,
    content: `Visual inspection has always been one of the primary ways humans assess food condition. Many visual changes are genuine indicators of underlying deterioration.

**Colour changes** are often meaningful. A banana moving from yellow to brown, a tomato softening and darkening, or leafy greens yellowing are all visible signs of biological change. However, colour alone is not always a reliable indicator — some colour changes are cosmetic while underlying quality remains good.

**Texture and firmness** change as produce deteriorates. Most fresh fruit and vegetables lose firmness as they age, due to the breakdown of cell walls.

**Surface condition** matters. Mould, visible lesions, soft spots, or discoloration at damaged areas can indicate advanced deterioration or microbial activity.

**Moisture loss** causes wilting and shrivelling in many vegetables.

Visual assessment is useful but has real limitations. It provides no information about internal condition, and some deterioration occurs without visible signs. This is why combining visual information with storage data can provide a more complete picture.`,
  },
  {
    id: 'image-based-freshness-assessment',
    title: 'How image analysis can identify freshness',
    summary: 'Computer vision can extract features from images that are associated with different freshness states.',
    category: 'ai-food',
    readTimeMinutes: 5,
    content: `Image analysis for food freshness assessment works by extracting visual features from photographs and relating those features to known freshness states.

In research settings, trained models have been developed that can identify features like colour distribution, surface texture, and edge characteristics from images of fruits and vegetables. These features are then used to classify the food into freshness categories.

The approach has genuine utility but also real limitations that are important to understand:

**What image analysis can potentially detect:** visible colour changes, surface texture, visible mould or lesions, shape changes from wilting or shrinkage.

**What image analysis cannot detect:** internal condition, smell, taste, invisible microbial growth, chemical composition changes that have no visual correlate.

**Factors that affect accuracy:** image quality, lighting conditions, camera angle, background, whether the food has surface dirt or packaging.

Research in this area continues to develop. Image-based freshness assessment is a useful tool, but it works best as part of a broader assessment that includes other available information.`,
  },
  {
    id: 'sensor-based-shelf-life-estimation',
    title: 'How sensor data can help estimate shelf life',
    summary: 'Environmental data from sensors can provide context that visual assessment alone cannot.',
    category: 'ai-food',
    readTimeMinutes: 4,
    content: `Sensor data — such as measurements of temperature, humidity, and time — can provide important context for shelf-life estimation that visual analysis alone cannot capture.

A piece of fruit may look visually fresh but have been stored at an unfavourable temperature for several days. Sensor data can reveal this context, allowing for a more complete assessment.

Research in post-harvest science has developed models that relate storage conditions to expected quality changes for many types of produce. These models typically use measured environmental data as inputs.

Common sensor measurements relevant to shelf-life estimation include:

- **Temperature** — typically one of the strongest predictors of shelf-life change
- **Humidity** — relevant for moisture-sensitive produce
- **Duration** — how long the produce has been in storage
- **Gas concentrations** — some advanced systems measure ethylene or CO₂ levels

The reliability of sensor-based estimates depends on the quality and completeness of the data, how well the measurement conditions represent the actual storage environment, and how applicable the underlying model is to the specific food type and variety.`,
  },
  {
    id: 'combining-data-sources',
    title: 'Why combining different data sources can be useful',
    summary: 'Image data and sensor data each have different strengths. Combining them can address the limitations of each.',
    category: 'ai-food',
    readTimeMinutes: 4,
    content: `Image analysis and sensor data each provide different types of information about food condition. Combining them is a research area with practical potential.

**Image data** captures current visible state — what the food looks like right now. It reflects the surface condition, colour, and texture at the moment of capture.

**Sensor/environmental data** captures the history and context of storage — what conditions the food has been exposed to over time.

Neither source is complete on its own. A food item might look visually fresh but have been stored poorly. Conversely, sensor data might indicate favourable storage conditions, but the food might have been damaged before storage.

When both types of information are available and combined, the resulting estimate can potentially address the blind spots of each individual source.

Research into multimodal approaches — combining visual and sensor information — is an active area of investigation. The practical benefit of combining these sources varies by food type, the quality of each input, and the approach used to integrate them.

POOTHAN is designed with this multimodal approach in mind, though the accuracy of any estimate will depend on the quality and completeness of the information provided.`,
  },
  {
    id: 'limitations-of-ai-prediction',
    title: 'Limitations of AI shelf-life prediction',
    summary: 'AI-based tools can provide useful estimates, but they have important limitations that are important to understand.',
    category: 'ai-food',
    readTimeMinutes: 5,
    content: `AI-based shelf-life and freshness prediction tools — including POOTHAN — have genuine utility but also real and important limitations.

**Estimates, not certainties.** Shelf-life prediction is inherently probabilistic. Even the most well-informed estimate is a range, not a guaranteed date. Individual items of the same food type can vary significantly in their actual shelf life due to factors that are difficult or impossible to measure.

**Training data matters.** AI models learn from data. A model trained primarily on one variety of a fruit, in one climate, with one type of storage, may not generalise well to different conditions. The applicable scope of any model depends heavily on the data it was trained on.

**Visual limitations.** Image analysis cannot detect internal condition, smell, taste, or invisible microbial growth. A food item can appear visually acceptable and still have reduced quality or safety.

**Sensor data limitations.** Sensor measurements represent the measured environment, which may not perfectly represent the actual conditions experienced by the food. Measurement errors, sensor placement, and sampling frequency all affect data quality.

**Not a food safety tool.** POOTHAN is a freshness and shelf-life estimation tool. It is not a food safety assessment system. If you have any doubt about whether a food item is safe to consume, the appropriate response is to use your own judgement, follow food safety guidance, or discard the item.

**Use as a guide, not a guarantee.** The purpose of a tool like POOTHAN is to provide a useful additional perspective — not to replace your own assessment or the guidance of food safety authorities.`,
  },
]
