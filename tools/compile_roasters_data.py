#!/usr/bin/env python3
"""
Compiles data/lists.json for SUMMA CURA's flagship 2026/27 edition:
The World's 100 Best Specialty Coffee Roasters.
Combines empirical purveyor co-citation rankings (probed_candidates.json)
with fact-checked workshop profiles, signature releases, and regional/national honours.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBED = json.loads((ROOT / "data" / "coffee-roasters" / "probed_candidates.json").read_text(encoding="utf-8"))[:100]

# Fact-checked workshop craft descriptions & signature releases for all 100 roasteries:
# (desc, sig_name, sig_origin, sig_spec, know)
CURATED = {
    "tim-wendelboe": (
        "Working from a small Grünerløkka roastery with fewer than a dozen multi-decade farm partners, Tim Wendelboe co-funds soil regeneration and varietal trials at origin—roasting ultra-clean, tea-like Nordic filter lots with zero dark-roast concessions.",
        "Finca Tamana Caturra", "El Pital, Huila · Colombia", "Washed · 250g",
        "Roasts Monday–Wednesday in Oslo; ships worldwide by tracked post and monthly seasonal subscription."
    ),
    "sey-coffee": (
        "Roasting beneath skylights in Bushwick on a Loring S35, Lance Schnorenberg and Tobin Polk publish farm-gate prices on every lot card and roast high-elevation washed Ethiopian, Colombian, and Andean micro-lots for clean, structured clarity.",
        "Banko Gotiti Landrace", "Gedeb, Yirgacheffe · Ethiopia", "Washed · 250g box",
        "Single boxes and 1–6 box monthly subscriptions ship worldwide from Brooklyn every week; peaks 3–4 weeks off roast."
    ),
    "la-cabra": (
        "Founded on Graven street in Aarhus and roasting on Loring convection drums in Copenhagen, La Cabra sources high-altitude micro-lots prized for lifted floral aromatics and stone-fruit sweetness.",
        "El Mirador Caturra", "Palestina, Huila · Colombia", "Washed · 200g box",
        "Ships globally in 200g signature boxes and monthly subscriptions alongside Danish stoneware by KH Würtz."
    ),
    "coffee-collective": (
        "Co-founded by Klaus Thomsen, Casper Engel Rasmussen, and Peter N. Dupont, Coffee Collective pioneered printing exact farmer-paid bonuses on every bag—anchored each harvest by Bolivian Gesha grown at 2,400 metres at Hacienda Takesi.",
        "Hacienda Takesi Gesha", "Yanacachi, Yungas · Bolivia", "Washed · 100g / 250g",
        "100% independent founder-and-employee structure; roasts and ships fresh from Godthåbsvej in Frederiksberg."
    ),
    "april-coffee": (
        "Founded in Copenhagen by Swedish brewer and roaster Patrik Rolf, April roasts small ultra-consistent batches engineered specifically around flat-bottom filter extraction and crisp terroir separation.",
        "Volcan Azul Caturra", "West Valley · Costa Rica", "Washed · 250g",
        "Ships worldwide from Ryesgade in Copenhagen in nitrogen-flushed bags and collector tins."
    ),
    "manhattan-coffee": (
        "Founded in Rotterdam by competition veterans Ben Morrow and Esther Maasdam, Manhattan splits its seasonal menu into approachable Regional lots through rare World Class competition Geshas and experimental fermentations.",
        "El Vergel / Letty Bermudez", "Cauca & Tolima · Colombia", "Thermal Shock · 250g",
        "Roasts to order in Rotterdam Harbour and ships weekly across Europe, North America, and Asia."
    ),
    "dak-coffee": (
        "Founded in Amsterdam by Louis-Philippe Boucher, DAK pairs meticulous light-filter roasting with bold sensory curation—turning small producer lots from Colombia, Ethiopia, and Kenya into collector-grade boxes.",
        "Milky Cake Cardamom Castillo", "Quindío · Colombia", "Thermal Shock · 200g box",
        "Ships globally from Amsterdam in matte 200g boxes; separate filter and espresso roast profiles for each lot."
    ),
    "koppi": (
        "Run independently in Helsingborg since 2007 by former Swedish barista champions Anne Lunell and Charles Nystrand, Koppi buys long-term single-estate lots from Costa Rica, Colombia, and Ethiopia and roasts them on a vintage cast-iron Gothot.",
        "Finca Las Lajas Perla Negra", "Sabanilla, Alajuela · Costa Rica", "Natural · 250g",
        "Small-batch drum roasts ship directly from Helsingborg to subscribers and multi-roaster bars worldwide."
    ),
    "friedhats": (
        "Founded in Amsterdam by Lex Wenneker and Dylan Sedgwick, Friedhats roasts clean single-origin filter and vibrant espresso lots packed into reusable screw-top apothecary bottles made from 100% post-consumer recycled plastic.",
        "Elida Estate Catuai", "Boquete · Panama", "Natural / Washed · 250g bottle",
        "Ships across Europe and worldwide from Westpoort, Amsterdam in signature recyclable bottles."
    ),
    "nomad-coffee": (
        "Started from a London street cart by Jordi Mestre before opening its Poblenou roastery lab in Barcelona, Nomad roasts bright seasonal filter and espresso lots sourced directly from small Latin American and East African producers.",
        "Las Brisas Caturra", "Huila · Colombia", "Washed · 250g",
        "Roasts weekly in Poblenou, Barcelona; ships whole-bean pouches across the EU and internationally."
    ),
    "ona-coffee": (
        "Founded in Canberra by World Barista Champion Sasa Sestic alongside Project Origin green sourcing, ONA pairs producer-level carbonic maceration and washed lot processing with precision Australian roasting.",
        "Aspen Reserve / Project Origin", "Gedeb & Boquete · Single Estate", "Washed & CM · 200g",
        "Roasts in Marrickville and Fyshwick; ships fresh across Australia and via international express."
    ),
    "onyx-coffee-lab": (
        "Independently owned by Jon and Andrea Allen in Northwest Arkansas, Onyx publishes green coffee pricing, roast curve data (temperature, time, Agtron), and brew recipes for every lot inside tactile embossed cartons.",
        "Geometry Filter Blend", "Colombia & Ethiopia · Traceable Lots", "Washed · 283g box",
        "Roasts daily on Loring Smart Roasters in Rogers, Arkansas and ships worldwide."
    ),
    "glitch-coffee": (
        "Operating out of Jinbocho in central Tokyo under Kiyokazu Suzuki, Glitch roasts exclusively light single-origin micro-lots—never blending—to highlight delicate varietal aromatics in clean hand-poured filter cups.",
        "Cauca El Paraiso Lychee Lot", "Piendamó, Cauca · Colombia", "Double Anaerobic · 150g",
        "Roasts in Tokyo and ships whole-bean 150g pouches internationally via DHL."
    ),
    "tanat-coffee": (
        "Known until 2025 as Kawa Coffee, Paris-based Tanat (founded by Alexis Gagnaire and Thibault Chas) roasts competition-calibre Colombian, Panamanian, and Ethiopian micro-lots in the 18th arrondissement.",
        "Finca Las Flores Chiroso", "Acevedo, Huila · Colombia", "Washed · 200g",
        "Roasts in Paris and dispatches fresh pouches across Europe and worldwide."
    ),
    "prodigal-coffee": (
        "Founded in Boulder, Colorado by coffee roasting researcher and author Scott Rao alongside Mark Michaelson, Prodigal applies data-driven roast telemetry to clean, high-scoring washed lots.",
        "Trinidad Washed Caturra", "Tolima · Colombia", "Washed · 250g",
        "Roasts weekly in Boulder on Loring convection drums; ships globally."
    ),
    "apollons-gold": (
        "Tucked into Tokyo, Apollon’s Gold roasts ultra-light Nordic-inspired lots recommended for long resting windows (35–50 days off roast) to unlock sweet, silky florals without a trace of roast bitterness.",
        "Kianyangi AB Washed", "Kirinyaga · Kenya", "Washed SL28/SL34 · 150g",
        "Ships worldwide from Tokyo in minimalist black pouches stamped with harvest and rest guidance."
    ),
    "leaves-coffee": (
        "From a tiny corner roastery in Honjo, Sumida-ku, Yasuo Ishii roasts small precision batches on a vintage Probat and Giesen—treating Tokyo neighborhood pour-over with championship-level green buying.",
        "La Virgen Huila Pink Bourbon", "Huila · Colombia", "Washed · 100g / 150g",
        "Roasts in Sumida-ku, Tokyo; international webshop ships fresh single-origin releases."
    ),
    "a-matter-of-concrete": (
        "Founded in Rotterdam by industrial designer Rob Kerkhoff, A Matter of Concrete (A.M.O.C.) tiers clean farm-separated lots from Classic through Mono and Rare in architectural minimalist boxes.",
        "Finca Soledad Sidra", "Intag Valley · Ecuador", "Washed · 100g / 200g",
        "Roasts to order in Rotterdam and supplies top multi-roaster bars across three continents."
    ),
    "black-and-white": (
        "Co-founded outside Raleigh by consecutive US Barista Champions Kyle Ramage and Lem Butler, Black & White bridges clean washed classics with vibrant co-fermented and anaerobic producer experiments.",
        "The Natural Seasonal Lot", "Worka Sakaro · Ethiopia", "Natural · 340g",
        "Roasts daily in Wake Forest, North Carolina; ships across the US and internationally."
    ),
    "drop-coffee": (
        "Led in Stockholm by World Coffee Roasting Vice-Champion Joanna Alm, Drop Coffee has committed since 2013 to 100% clean, bright Nordic filter-roast profiles highlighting citric sweetness and origin terroir.",
        "Los Pirineos Pacamara", "Usulután · El Salvador", "Honey / Washed · 250g",
        "Roasts in Rosersberg, Stockholm and ships worldwide in square kraft cartons."
    ),
    "morgon-coffee": (
        "Founded at Gothenburg harbour by Markus Vestergaard, Joanna Alm alumni Christian Gullbrandsson, and Gabriella Runesson, Morgon works year-over-year with the same small network of family producers.",
        "Christian Munoz Pink Bourbon", "Acevedo, Huila · Colombia", "Washed · 250g",
        "Hand-packed in Gothenburg in illustrated blue boxes and shipped globally."
    ),
    "square-mile": (
        "Co-founded in East London by Anette Moldvaer and James Hoffmann, Square Mile combines rigorous sensory QC and water chemistry testing with enduring seasonal benchmarks.",
        "Red Brick Seasonal Espresso", "Huila & Jinotega · Seasonal Lots", "Washed · 350g",
        "Roasts daily in Walthamstow, London and ships fresh worldwide."
    ),
    "passenger-coffee": (
        "Passenger preserves every incoming green coffee lot in deep-freeze cold storage in Lancaster, Pennsylvania—locking in harvest-week vibrancy so coffees roasted months later taste freshly landed.",
        "Heza Foundational Lot", "Kayanza · Burundi", "Washed Bourbon · 283g",
        "All green inventory kept frozen at 0°F until roast day in Lancaster, PA."
    ),
    "momos-coffee": (
        "Grown from a tiny booth beside Oncheonjang Station in Busan and led by World Barista Champion Jooyeon Jeon, Momos operates a monumental dockside roastery dedicated to direct-relationship lots.",
        "Esmeralda Special / Yeongdo", "Boquete & Ethiopia · Direct Trade", "Washed · 200g",
        "Roasts in Busan port; ships across Korea and international orders."
    ),
    "market-lane": (
        "Melbourne’s benchmark neighborhood roaster since 2009, Market Lane roasts exclusively small-lot seasonal filter and espresso coffees with exhaustive farm provenance notes.",
        "Canta Rana Maragogype", "Dipilto, Nueva Segovia · Nicaragua", "Washed · 250g",
        "Roasts in Brunswick East, Melbourne; carbon-neutral delivery across Australia."
    ),
    "heart-roasters": (
        "Founded in Portland, Oregon by Finnish snowboarder Wille Yli-Luoma, Heart brought uncompromisingly crisp, juicy Nordic light roasting to the American Pacific Northwest.",
        "Kenya Gathaithi AA", "Nyeri · Kenya", "Washed SL28 · 283g",
        "Roasts on East Burnside / Woodstock in Portland and ships fresh every week."
    ),
    "colonna-coffee": (
        "Founded in Bath by three-time UK Barista Champion Maxwell Colonna-Dashwood, Colonna splits its sourcing into Foundational, Rare, and Ultra-Rare lots alongside pioneering specialty capsule engineering.",
        "Rare Genre Washed Gesha", "Pichincha · Ecuador", "Washed · 200g",
        "Roasts near Bath, UK and ships beans globally."
    ),
    "five-elephant": (
        "Founded in Kreuzberg, Berlin by Kris Schackman, Five Elephant pairs long-standing East African and Brazilian direct farm partnerships with delicate, sweet Berlin light roasts.",
        "Kamwangi AA", "Kirinyaga · Kenya", "Washed SL28/SL34 · 250g",
        "Roasts in Berlin and dispatches weekly across Europe and worldwide."
    ),
    "mame-coffee": (
        "Founded in Zurich by Swiss champions Mathieu Theis and Emi Fukahori (2018 World Brewers Cup Champion), MAME curates flavor-wheel-mapped micro-lots roasted for crystal-clear filter and modern espresso.",
        "Finca Hartmann Gesha", "Santa Clara, Chiriquí · Panama", "Natural · 200g",
        "Roasts in Zurich and ships throughout Switzerland, the EU, and overseas."
    ),
    "weekenders-coffee": (
        "Hidden behind a parking lot in Tominokoji, Kyoto, Masahiro Kaneko’s Weekenders brought delicate, floral Nordic-influenced light roasting into the heart of Japan’s traditional dark-roast kissaten capital.",
        "Rwanda Huye Mountain", "Huye · Rwanda", "Washed Red Bourbon · 200g",
        "Roasts in Kyoto on a custom drum setup and ships internationally."
    ),
    "ilse-coffee": (
        "Run in North Canaan, Connecticut by Michal Kapustka and Carlyanne, Ilse focuses tightly on sweet, ultra-clean washed coffees from Colombia, Ethiopia, Honduras, and Peru.",
        "Jeimy Aguilar Parainema", "Santa Bárbara · Honduras", "Washed · 250g box",
        "Roasts weekly in rural Connecticut; stocked by top multi-roaster bars nationwide."
    ),
    "gardelli": (
        "Founded in Forlì, Italy by World Coffee Roasting Champion Rubens Gardelli, Gardelli scores and roasts tiny nano-lots and competition rarities in northern Italy.",
        "Nestor Lasso Ombligon", "Pitalito, Huila · Colombia", "Natural · 250g",
        "Roasts to order in Forlì on custom-modified machines and ships worldwide."
    ),
    "the-barn": (
        "Founded in Berlin Mitte in 2010 by Ralf Rüller, The Barn strictly separates omni-free dedicated filter and espresso roast profiles, refusing dark roasts and milk-heavy sweeteners.",
        "Volcan Azul Gesha / Daterra", "West Valley & Cerrado · Single Estate", "Washed / Low-Caf · 250g",
        "Roasts in Berlin-Wedding and ships worldwide via tracked courier."
    ),
    "proud-mary": (
        "Founded in Collingwood, Melbourne by Nolan and Shari Hirte, Proud Mary pairs iconic daily espresso benchmarks with wild auction-winning Panama Geshas roasted in both Melbourne and Portland.",
        "Humbler & Deluxe Gesha", "Brazil, El Salvador & Boquete", "Natural & Washed · 250g / 100g",
        "Roasts in Melbourne and Austin/Portland for rapid Pacific and North American shipping."
    ),
    "assembly-coffee": (
        "Housed inside an old Brixton fire station in South London, Assembly works exclusively with independent specialty cafés and discerning home brewers on small, traceable single-origin releases.",
        "El Placer Pink Bourbon", "Quindío · Colombia", "Washed · 200g",
        "Roasts in Brixton, London in compostable matte grey pouches."
    ),
    "subtext-coffee": (
        "Operating from a rail-corridor industrial bay in West Toronto, Subtext roasts exclusively light, transparent seasonal lots on a Loring Falcon without offering dark blends.",
        "Pepe Jijón Mejorado", "Imbabura · Ecuador", "Washed · 250g",
        "Ships weekly across Canada, the United States, and international destinations."
    ),
    "bonanza-coffee": (
        "Berlin’s pioneering third-wave roastery since 2006 (co-founded by Kiduk Reus and Yumi Choi), Bonanza roasts clean, sweet single-origin lots on vintage cast-iron Probat drums in Kreuzberg.",
        "Sasaba Washed Heirloom", "Guji · Ethiopia", "Washed · 250g",
        "Roasts in Berlin-Kreuzberg behind Adalbertstraße and ships globally."
    ),
    "luna-coffee": (
        "Run by Nate Welland and Laura Perry outside Vancouver, Luna publishes playful, jargon-free transparency reports and roasts clean, vibrant washed lots for filter sweetness.",
        "Technicolor Washed Caturra", "Nariño · Colombia", "Washed · 250g",
        "Roasts every Tuesday in Langley, BC and ships across Canada and the US."
    ),
    "september-coffee": (
        "Founded near Ottawa by Kyle Rowsell, September Coffee quickly became a brewer favorite for hyper-clean Loring filter roasts and transparent green-cost breakdowns.",
        "Diego Bermudez Castillo", "Cauca · Colombia", "Thermal Shock · 250g",
        "Roasts in Stittsville, Ontario; ships worldwide in minimalist earth-toned pouches."
    ),
    "standout-coffee": (
        "Founded in Stockholm by Swedish champions Alexander Ruas and Oskar Garberg, Standout pairs ultra-clean Scandinavian everyday filter lots with rare competition-grade auction releases.",
        "Finca Milan Nitro Caturra", "Risaralda · Colombia", "Cultured Washed · 250g",
        "Roasts in Stockholm and dispatches globally via DHL Express."
    ),
    "calendar-coffee": (
        "Founded in Barna on Galway Bay by Zarah Lawless and Dan O’Regan, Calendar organizes every coffee around real seasonal harvest calendars so nothing sits past peak green freshness.",
        "Chelbesa Organic", "Gedeb, Yirgacheffe · Ethiopia", "Washed · 250g",
        "Certified B-Corp roasting on Ireland’s west coast with European & UK shipping."
    ),
    "datura-coffee": (
        "Paris micro-roastery dedicated to ultra-clean filter roasting, focused strictly on ultra-high-elevation washed Mejorados, Sidras, and Ethiopian landraces roasted light for maximum clarity.",
        "Gerba Dogo Landrace", "Bona Zuria, Sidama · Ethiopia", "Washed · 200g",
        "Roasts in small batches in Paris; stocked by Dayglow, Sigma UK, and top brew bars."
    ),
    "simple-kaffa": (
        "Founded in Taipei by 2016 World Barista Champion Berg Wu, Simple Kaffa roasts clean Taiwanese mountain lots alongside benchmark Ethiopian and Panamanian competition coffees.",
        "Alishan Zouzhiyuan SL34", "Chiayi County · Taiwan", "Washed · 100g / 200g",
        "Roasts at Huashan flagship in Taipei and ships internationally."
    ),
    "frukt-coffee": (
        "Founded on the southwest coast of Finland in Turku by Samu Veteli, Frukt roasts clean, unmanipulated washed and natural lots that taste effortlessly sweet and fruit-forward.",
        "Mutheka Farmers Co-op AB", "Nyeri · Kenya", "Washed · 250g",
        "Roasts weekly in Turku, Finland and ships across Europe and worldwide."
    ),
    "substance-cafe": (
        "Inside an intimate reservation-style brew bar in Paris’s 2nd arrondissement, Joachim Morceau roasts tiny runs of competition-tier Geshas and high-grown micro-lots with obsessive precision.",
        "Finca Sophia Gesha", "Nueva Suiza, Volcán · Panama", "Honey / Washed · 100g",
        "Small micro-roast drops released online and at Rue Dussoubs, Paris."
    ),
    "archers-coffee": (
        "Operating an advanced sensory lab and roastery in Sharjah, UAE, Archers sources over a hundred distinct micro-lots a year directly from Panama, Ethiopia, Yemen, and Colombia.",
        "Janson Lot Gesha", "Volcán · Panama", "Natural · 100g / 250g",
        "Roasts in Sharjah Industrial Area with chilled air-freight shipping worldwide."
    ),
    "monogram-coffee": (
        "Founded in Calgary by national barista champion Ben Put with Jeremy Ho and Justin Eyford, Monogram balances sweet, approachable washed filter lots with competition reserve drops.",
        "Warmth & Filter Reserve", "Huila & Gedeb · Traceable Lots", "Washed · 300g",
        "Roasts in Calgary, Alberta and ships across North America."
    ),
    "bluebird-coffee": (
        "Roasting in the KwaZulu-Natal Midlands of South Africa under Dario Scilipoti, Bluebird has put South African roasting on international multi-roaster shelves from Los Angeles to London.",
        "Gichathaini AA", "Nyeri · Kenya", "Washed · 250g",
        "Roasts in Howick, South Africa and ships worldwide."
    ),
    "hex-coffee": (
        "Founded in Charlotte, North Carolina by Tanner Morita, Tanner Morita, Chandler Rentz, and Matt, HEX roasts strictly clean washed single-origin coffees on a Loring S35 in Camp North End.",
        "Kecho Anderacha", "Gera, Jimma · Ethiopia", "Honey · 283g box",
        "Ships weekly across the US and abroad in minimalist white cartons."
    ),
    "tandem-coffee": (
        "Founded in a converted 1960s gas station in Portland, Maine by Will and Kathleen Pratt, Tandem roasts bright, unpretentious single-origin filter coffees with unmistakable New England warmth.",
        "Worka Chelbesa", "Gedeb · Ethiopia", "Washed · 340g",
        "Roasts on Anderson Street in East Bayside, Portland, Maine."
    ),
    "hatch-crafted": (
        "Operating a dedicated roastery lab in Markham north of Toronto, Hatch specializes in small-lot experimental varieties—Pink Bourbon, Sidra, Eugenioides, and Gesha—roasted light for pour-over.",
        "El Paraiso Lychee / Gamma", "Cauca · Colombia", "Thermal Shock · 200g",
        "Roasts weekly in Ontario with North American and global shipping."
    ),
    "fuglen": (
        "Originating in Oslo in 1963 and expanding to Shibuya, Tokyo in 2012, Fuglen roasts transparent Nordic filter profiles designed to drink clean and fruit-bright without milk or sugar.",
        "Karinga AB", "Kiambu · Kenya", "Washed · 200g",
        "Roasts in Oslo and Tokyo with separate European and Asian dispatch."
    ),
    "kurasu": (
        "Founded near Kyoto Station by Yozo Otsuki, Kurasu roasts gentle, sweet Japanese light-to-medium filter lots in Nishijin while spotlighting small partner roasteries across Japan.",
        "House Light Filter Single Origin", "Yirgacheffe · Ethiopia", "Washed · 200g",
        "Roasts in Kyoto and ships worldwide alongside Japanese ceramic brewers."
    ),
    "philocoffea": (
        "Founded in Funabashi, Chiba by 2016 World Brewers Cup Champion Tetsu Kasuya (creator of the 4:6 pour-over method), Philocoffea roasts aromatic lots calibrated for sweet home hand-brewing.",
        "4:6 Method Seasonal Lot", "Boquete & Huila", "Washed / Natural · 100g",
        "Roasts in Chiba, Japan and ships globally."
    ),
    "onibus-coffee": (
        "Founded in Tokyo by Atsushi Sakao across tiny timber railway-side bars in Okusawa and Nakameguro, Onibus roasts juicy, bright washed East African and Central American coffees.",
        "Guji Dimtu Tero", "Oromia · Ethiopia", "Washed · 200g",
        "Roasts in Yakumo, Meguro-ku, Tokyo with international shipping."
    ),
    "lilo-coffee": (
        "Operating out of Shinsaibashi, Osaka under Keita Nakamura, LiLo roasts over twenty distinct single-origin lots at a time with vivid, high-sweetness light and medium profiles.",
        "Ethiopia Chelchele", "Gedeb · Ethiopia", "Natural · 150g",
        "Roasts in central Osaka and ships internationally."
    ),
    "coffee-county": (
        "Founded in Kurume, Fukuoka after Moriaki Shinohara lived in Nicaragua studying farm processing firsthand, Coffee County brings rare producer intimacy to Kyushu’s coffee culture.",
        "Laoni Ethiopia Kurume Lot", "Guji · Ethiopia", "Honey · 200g",
        "Roasts in Fukuoka Prefecture and ships nationwide and abroad."
    ),
    "single-o": (
        "Pioneering Surry Hills roaster in Sydney since 2003 (formerly Single Origin Roasters), Single O helped invent tap-served batch filter bars and biodegradable drip-bag parachutes.",
        "Reservoir & Single Estate Filter", "Kenyan & Colombian Lots", "Washed · 250g",
        "Solar-powered roastery in Botany, Sydney with Australian & Tokyo operations."
    ),
    "fritz-coffee": (
        "Housed inside restored traditional Korean hanok courtyards in Mapo, Seoul and co-founded by green buyer BK Kim, Fritz pairs direct-trade Indian, Costa Rican, and Ethiopian lots with playful retro seal graphics.",
        "Old Dog & Cheongnyangni Single Origin", "Costa Rica & India", "Washed · 200g",
        "Roasts daily in Seoul with direct farm visits every harvest."
    ),
    "terarosa": (
        "Started inside an old pine forest in coastal Gangneung by Yong-Deok Kim in 2002, Terarosa laid the foundation for Korean specialty green buying directly from Cup of Excellence farms.",
        "Rwanda Musasa Dukunde Kawa", "Gakenke · Rwanda", "Washed · 250g",
        "Roasts at its Gangneung coffee factory museum on Korea’s east coast."
    ),
    "code-black": (
        "Roasting out of double-warehouse headquarters on Weston Street in Brunswick, Melbourne, Code Black pairs rigorous origin sourcing with clean Victorian filter and espresso craftsmanship.",
        "Ex-Wife & Seasonal Filter Micro-lot", "Ethiopia & Colombia", "Washed · 250g",
        "Roasts daily in Brunswick, Melbourne."
    ),
    "seven-seeds": (
        "Founded in Carlton, Melbourne in 2007 by Mark Dundon and Bridget Amor, Seven Seeds publishes full farm-gate transparency prices far above Fairtrade minimums on every release.",
        "San Pedro Necta", "Huehuetenango · Guatemala", "Washed Bourbon · 250g",
        "Roasts in Fairfield, Melbourne with full transparent pricing."
    ),
    "prolog-coffee": (
        "Founded in Copenhagen’s Meatpacking District by Jonas Gehl and Sebastian Quistorff, Prolog roasts balanced, honey-sweet Nordic filter coffees with restrained acidity and velvety body.",
        "Finca El Carmen", "Ahuachapán · El Salvador", "Washed Bourbon · 250g",
        "Roasts in Copenhagen and ships across Europe and worldwide."
    ),
    "small-batch": (
        "Tucked into North Melbourne since 2008, Small Batch Roasting Co. maintains multi-year relationships with the same handful of Central American and East African smallholder farms.",
        "Candyman & Los Pirineos", "El Salvador & Ethiopia", "Washed · 250g",
        "Roasts weekly in North Melbourne."
    ),
    "swerl-coffee": (
        "Run on Sweden’s west coast in Falkenberg by Beatrice Törnros and Daniel, Swerl roasts bright micro-lots inspired equally by Nordic clarity and coastal surf culture.",
        "Gachatha AA", "Nyeri · Kenya", "Washed · 250g",
        "Roasts in small batches in Halland, Sweden and ships worldwide."
    ),
    "artificer-coffee": (
        "Founded in Surry Hills, Sydney by Shoji Sasa and Dan Yee—serving exclusively coffee with zero food distractions—Artificer roasts taut, sweet small-batch lots on site.",
        "Huila Pink Bourbon Filter", "Huila · Colombia", "Washed · 250g",
        "Roasts on Bourke Street, Surry Hills, Sydney."
    ),
    "rose-coffee": (
        "Founded in Zurich by Cloudia and Tobias, Rose Coffee Roasters focuses on rare botanical varieties—Typica Mejorado, Eugenoides, Sidra, and Chiroso—roasted ultra-clean.",
        "Nestor Lasso Chiroso", "Huila · Colombia", "Washed · 200g",
        "Roasts in Zurich and ships across Europe and globally."
    ),
    "coffea-circulor": (
        "Founded by Ivica Cvetanovski in Scandinavia, Coffea Circulor co-produces experimental lots in Kenya, Panama, and Ethiopia while returning full project revenue shares to partner farms.",
        "Kenya Batian NX", "Nyeri · Kenya", "Washed · 250g",
        "Roasts to order in Gothenburg, Sweden with free worldwide DHL tiers."
    ),
    "man-versus-machine": (
        "Founded in Munich’s Glockenbachviertel in 2014 by Marco Mehrwald and Conny Mehrwald, Man Versus Machine roasts clean, bright single-origin lots behind its trademark hand-drawn crocodile mark.",
        "Bumbogo Washed Bourbon", "Gakenke · Rwanda", "Washed · 250g",
        "Roasts in Munich and ships fresh across Germany and Europe."
    ),
    "kaffeelix": (
        "Run in St. Pölten west of Vienna by multi-time Austrian Roasting Champion Felix Teiretzbacher, Kaffeelix combines precision Loring telemetry with direct Latin American farm partnerships.",
        "Inza Regional Cauca", "Inzá, Cauca · Colombia", "Washed · 250g",
        "100% solar-assisted roasting in Lower Austria; ships EU-wide."
    ),
    "jb-kaffee": (
        "Founded outside Munich in Dachau by Johannes Bayer—one of Germany’s earliest champions of light Scandinavian filter roasting—JB Kaffee roasts crisp, unadorned single-farm lots.",
        "Kieni AA", "Nyeri · Kenya", "Washed SL28 · 250g",
        "Roasts in Dachau near Munich and ships fresh across Europe."
    ),
    "19grams": (
        "Starting in Berlin-Friedrichshain in 2002 as Tres Cabezas, 19grams helped ignite German third-wave roasting and maintains direct seasonal sourcing across Colombia, Ethiopia, and Costa Rica.",
        "Wild at Heart & Rocko Mountain", "Yirgacheffe · Ethiopia", "Natural / Washed · 250g",
        "Roasts at Schlesische Straße in Berlin-Kreuzberg."
    ),
    "fjord-coffee": (
        "Founded in Berlin in 2016 exclusively to roast high-scoring filter and modern espresso micro-lots, Fjord focuses on juicy stone-fruit clarity in vibrant cobalt-blue pouches.",
        "Halo Beriti Washed", "Gedeb · Ethiopia", "Washed · 250g",
        "Roasts weekly in Berlin-Hohenschönhausen and ships globally."
    ),
    "casino-mocca": (
        "Founded in Budapest in 2013 by three Hungarian coffee obsessives, Casino Mocca elevated Central European specialty roasting with crystal-clear Loring filter roasts and minimalist typography.",
        "Rukira AB", "Murang’a · Kenya", "Washed · 250g",
        "Roasts in Budapest and supplies specialty bars across Central Europe."
    ),
    "doubleshot": (
        "Founded near Prague in 2010 by Jaroslav Tuček and Kamil Vávra, Doubleshot travels to Central America and East Africa every harvest to buy direct micro-lots for the Czech specialty scene.",
        "Finca Tamana / Elida Lot", "Huila & Boquete", "Washed · 250g",
        "Roasts north of Prague with EU shipping."
    ),
    "fathers-coffee": (
        "Born in the industrial Moravian city of Ostrava, Father’s Coffee Roastery pairs clean, fruit-sweet Czech roasting with botanical packaging artwork and traceable smallholder sourcing.",
        "Gikirima AA", "Nyeri · Kenya", "Washed · 250g",
        "Roasts in Ostrava, Czech Republic and ships across Europe."
    ),
    "3fe-coffee": (
        "Founded in Dublin by World Barista Championship finalist Colin Harmon, 3fe (Third Floor Espresso) anchors Irish specialty coffee through long-term farm partnerships in Bolivia, Nicaragua, and Kenya.",
        "Finca La Llama", "Caranavi · Bolivia", "Washed Caturra · 250g",
        "Roasts in Glasnevin, Dublin and ships internationally."
    ),
    "process-coffee": (
        "Founded in Belfast by Ben Hamilton, Process pushes Northern Irish roasting onto global brew bars with clean, expressive micro-lots and unmistakable tactile graphic boxes.",
        "La Claudina Chiroso", "Ciudad Bolívar, Antioquia · Colombia", "Washed · 200g",
        "Roasts in Belfast and ships worldwide."
    ),
    "origin-coffee": (
        "Founded on Cornwall’s Lizard Peninsula in 2004 by Tom Sobey, Certified B-Corp Origin Coffee works directly at farm gate in El Salvador, Colombia, and Brazil.",
        "San Ernesto / Los Altos", "Santa Ana & Jinotega", "Washed · 250g",
        "Roasts in Porthleven, Cornwall and ships UK & internationally."
    ),
    "sweven-coffee": (
        "Operating in Bristol since 2019, Sweven specializes in rare varietals—Ají Bourbon, Pink Bourbon, Striped Bourbon, and Gesha—roasted light for layered aromatic complexity.",
        "El Encanto Ají Bourbon", "Huila · Colombia", "Natural / Washed · 200g",
        "Roasts in Bristol, UK and dispatches worldwide."
    ),
    "special-guests": (
        "Founded in Marylebone, London by multi-time UK Barista Champion Paul Ross, Special Guests curates rare competition-level lots alongside transparent everyday single origins.",
        "Las Perlitas Pink Bourbon", "Huila · Colombia", "Washed · 200g",
        "Roasts in London and ships globally."
    ),
    "round-hill": (
        "Roasting in rural Somerset outside Bath since 2012 under Eddie Twitchett, Round Hill focuses on sweet, structured Central and South American washed coffees.",
        "Circles & Santa Barbara Single Lot", "Santa Bárbara · Honduras", "Washed Pacas · 250g",
        "Roasts in Radstock near Bath and ships across the UK and EU."
    ),
    "mok-coffee": (
        "Founded in Leuven in 2012 by Jens Crabbé before expanding to Brussels, MOK roasts ultra-clean, transparent Belgian light-filter profiles on a Loring Falcon.",
        "Worka Sakaro", "Gedeb · Ethiopia", "Washed · 250g",
        "Roasts in Brussels along Rue Antoine Dansaert and ships across Europe."
    ),
    "dark-arts": (
        "Roasting in Homerton, East London since 2014, Dark Arts pairs punk irreverence on the bag with dead-serious Cup of Excellence and smallholder green buying inside.",
        "Dragon’s Breath & Single Farm Filter", "Ethiopia & Guatemala", "Washed / Natural · 250g",
        "Roasts in Hackney, East London and in Japan (Hayama)."
    ),
    "moklair": (
        "Nestled in Reims in the Champagne region, Moklair applies winegrower parcel thinking to light-roasted single-farm coffees from Ethiopia, Peru, and Colombia.",
        "Bishan Dimo Washed", "Shakisso, Guji · Ethiopia", "Washed · 250g",
        "Roasts weekly in Reims, France and ships across Europe."
    ),
    "kb-coffee": (
        "Operating near Pigalle in Paris’s 9th arrondissement under Nicolas Piégay, KB roasts vibrant, fruit-lifted micro-lots on a Loring roaster for Parisian and international filter enthusiasts.",
        "Aroma Nativo Pink Bourbon", "Huila · Colombia", "Honey / Washed · 250g",
        "Roasts in Paris and ships EU-wide."
    ),
    "terres-de-cafe": (
        "Founded in Paris in 2009 by Christophe Servell (Best Roaster in France), Terres de Café helped pioneer specialty Grand Cru single-estate coffee culture across France.",
        "Volcan Azul & Ethiopian Forest Lots", "Costa Rica & Bench Maji", "Washed / Natural · 250g",
        "Roasts in the Paris region using 100% traceable farm lots."
    ),
    "ditta-artigianale": (
        "Co-founded in Florence in 2013 by three-time Italian Barista Champion Francesco Sanapo, Ditta Artigianale challenges dark Italian commodity espresso with traceable single-farm micro-lots.",
        "MammaMia & Finca San Luis", "Colombia & El Salvador", "Washed · 250g",
        "Roasts in Florence, Tuscany and ships across Europe."
    ),
    "bob-coffee-lab": (
        "Co-founded in Bucharest by 2016 World Coffee Roasting Champion Alexandru Niculae and Paul Ungureanu, BOB Coffee Lab anchors Eastern Europe’s competition-grade roasting movement.",
        "La Claudina / Ethiopian Heirloom", "Antioquia & Sidama", "Washed · 250g",
        "Roasts in Bucharest, Romania and ships across the EU."
    ),
    "right-side-coffee": (
        "Founded outside Barcelona in Castelldefels by World Roasting Vice-Champion Joaquin Parra, Right Side bypasses brokers to source custom-fermented micro-lots directly from producers.",
        "Shantawene & Las Lajas", "Sidama · Ethiopia", "Natural · 250g",
        "Roasts weekly on the Catalan coast near Barcelona."
    ),
    "hola-coffee": (
        "Founded in Lavapiés, Madrid by Spanish Barista Champion Nolo Botana and World Roasting Championship finalist Pablo Caballero, Hola roasts joyful, crystal-sweet seasonal lots.",
        "Lucero & El Cielito Parainema", "Santa Bárbara · Honduras", "Washed · 250g",
        "Roasts in Madrid and ships fresh across Spain and Europe."
    ),
    "nylon-coffee": (
        "Tucked into Everton Park in Singapore since 2012, Dennis Tang and Jia Min travel yearly to Central America and East Africa to buy clean, enduring smallholder lots.",
        "Finca Licho Red Catuai", "West Valley · Costa Rica", "White Honey · 250g",
        "Roasts in Everton Park, Singapore with international shipping."
    ),
    "cupping-room": (
        "Founded in Sheung Wan, Hong Kong by multiple-time World Barista Championship finalist Kapo Chiu, Cupping Room roasts elite Panama Geshas and sweet daily filter single origins.",
        "Hacienda La Esmeralda & Competition Lots", "Boquete · Panama", "Washed / Natural · 200g",
        "Roasts in Hong Kong and dispatches across Asia-Pacific."
    ),
    "homeground-coffee": (
        "Founded in Singapore by Elysia Tan, Homeground designs approachable, precision-roasted single-origin filter coffees calibrated for clean home pour-over extraction.",
        "Keramo Washed Landrace", "Sidama · Ethiopia", "Washed · 200g",
        "Roasts in Singapore and ships regionally and internationally."
    ),
    "one-half-coffee": (
        "Founded in Petaling Jaya outside Kuala Lumpur by three-time Malaysia Barista Champion Keith Koay, One Half leads Southeast Asia’s light-roast micro-lot wave.",
        "Finca Deborah / Ethiopian Filter", "Volcán & Gedeb", "Washed · 200g",
        "Roasts in Selangor, Malaysia with international shipping."
    ),
    "20grams": (
        "Independent Singapore roastery along North Bridge Road roasting small-batch Brazilian, Ethiopian, and Colombian single-estate coffees with clean tropical sweetness.",
        "Fazenda Matão & Halo Hartume", "Minas Gerais & Gedeb", "Natural & Washed · 250g",
        "Roasts fresh in Singapore."
    ),
    "hydrangea-coffee": (
        "Run out of Berkeley, California by Bill Guan, Hydrangea focuses intently on expressive aromatic varieties—cultured washes, thermal-shock Pink Bourbons, and floral Geshas—roasted ultra-light.",
        "Letty Bermudez / El Vergel", "Cauca & Tolima · Colombia", "Thermal Shock · 227g",
        "Roasts to order in Berkeley, CA and ships across North America."
    ),
    "flower-child": (
        "Founded in Oakland, California by Prestinatti, Flower Child takes the opposite California lane: zero co-ferments, 100% clean high-elevation washed coffees roasted for delicate tea-like transparency.",
        "El Obraje Washed Caturra", "Nariño · Colombia", "Washed · 250g",
        "Roasts in Oakland, California; beloved across r/pourover for pure washed lots."
    ),
    "oma-coffee": (
        "Hong Kong micro-roastery dedicated to light-roasted high-grown Ethiopian, Kenyan, and Andean filter lots packed in clean minimalist white pouches.",
        "Panorama Gesha & Kenyan AA", "Colombia & Nyeri", "Washed · 200g",
        "Roasts in Hong Kong and ships internationally."
    ),
    "botz-coffee": (
        "Run as a tiny one-person studio roastery in Whiting, Indiana by Daniel Botz, Botz releases small drops of clean, sweet washed lots inside hand-stamped robot-emblem bags.",
        "San Pedro Washed Bourbon", "Cajamarca · Peru", "Washed · 250g",
        "Small-batch drops roast in Whiting, Indiana and sell out fast."
    ),
}

# Compute Regional & National #1 Honours automatically from rank order
seen_regions = set()
seen_countries = set()
country_counts = {}
for c in PROBED:
    country_counts[c["country"]] = country_counts.get(c["country"], 0) + 1

entries = []
for idx, c in enumerate(PROBED, 1):
    slug = c["slug"]
    honours = []
    if c["region"] not in seen_regions:
        seen_regions.add(c["region"])
        honours.append(f"N° 1 in {c['region']}")
    if c["country"] not in seen_countries:
        seen_countries.add(c["country"])
        if country_counts[c["country"]] >= 2 or idx <= 50:
            h = f"N° 1 in {c['country']}"
            if h not in honours:
                honours.append(h)

    desc, sig_name, sig_origin, sig_spec, know = CURATED[slug]
    entries.append({
        "rank": idx,
        "slug": slug,
        "name": c["name"],
        "city": c["city"],
        "country": c["country"],
        "region": c["region"],
        "place": f"{c['city']}, {c['country']}",
        "byline": f"{c['city']}, {c['country']} · {c['founded']}",
        "founded": c["founded"],
        "url": c["url"],
        "honours": honours,
        "desc": desc,
        "sig_name": sig_name,
        "sig_origin": sig_origin,
        "sig_spec": sig_spec,
        "know": know,
        "craft": f"{sig_name} ({sig_origin})",
    })

out_data = {
    "season": "2026/27",
    "forthcoming": [
        {"title": "The World’s 100 Best Kitchen Knife Makers", "pillar": "Cutlery & Forging", "note": "Sanjo, Sakai, Echizen, Solingen, Sheffield & independent bladesmiths"},
        {"title": "The World’s 100 Best Welted Shoemakers", "pillar": "Cordwaining", "note": "Goodyear-welted & hand-welted workshops in Northampton, Florence, Tokyo & Budapest"},
        {"title": "The World’s 50 Best Independent Watchmakers", "pillar": "Horology", "note": "Bench ateliers & independent manufactures outside conglomerate groups"},
        {"title": "The World’s 50 Best Woollen & Cashmere Mills", "pillar": "Textiles", "note": "In-house weaving & knitting mills in Scotland, Donegal, Biella, Wakayama & Maine"},
    ],
    "lists": [
        {
            "slug": "coffee-roasters",
            "title": "The World’s 100 Best Specialty Coffee Roasters",
            "short": "Specialty Coffee Roasters",
            "unit": "roasteries",
            "medium": "Coffee Roaster",
            "pillar": "Roasting & Terroir",
            "arc": "SPECIALTY COFFEE ROASTERS",
            "scope": "Independent roasteries buying farm-traceable green lots and roasting in-house—ranked by multi-roaster purveyor stockists and specialist brewer consensus, anchored by each workshop’s signature release.",
            "eligible": [
                "Specialty coffee roasting is the primary craft of the house, roasting green lots in-house on its own drums or convection machines.",
                "Publishes farm, washing-station, producer, or regional lot traceability and ships whole-bean coffee directly to home brewers.",
                "Majority-owned and controlled independently by its founders, roasters, employees, or an independent family.",
                "Not eligible: subsidiaries of multinational food and beverage conglomerates (Nestlé / Blue Bottle, JDE Peet’s / Intelligentsia / Stumptown, Chobani / La Colombe, Lavazza, Starbucks), white-label toll-roasted brands, and dark-roast commodity chains."
            ],
            "entries": entries,
        }
    ]
}

out_path = ROOT / "data" / "lists.json"
out_path.write_text(json.dumps(out_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Wrote {out_path} with {len(entries)} entries across {len(country_counts)} countries.")
