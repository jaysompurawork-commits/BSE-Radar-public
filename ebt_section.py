# ===========================================================================
# EBT (ENVIRONMENTAL BIOTECHNOLOGY) — Answer Key + Notes
# ===========================================================================
def build_ebt_notes(flow):
    flow.append(Paragraph("EBT — Environmental Biotechnology — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III — Waste Treatment & Environmental Biotechnology", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Waste — Definition, Types & Treatment Objectives",
        "<b>Waste</b> is any unwanted or discarded material generated from human activities, industries, hospitals, agriculture, and households. <b>Waste treatment</b> is the process of collecting, processing, converting, and disposing of waste in a safe and environmentally acceptable manner.<br/>"
        "<b>Main objectives:</b> reduce volume and toxicity of waste; recover useful materials and energy; prevent environmental pollution; protect human health; promote recycling and resource recovery; reduce waste sent to landfills.<br/>"
        "<b>General waste-management sequence:</b> waste generation → segregation → collection → transportation → treatment → resource recovery → final disposal.<br/>"
        "<b>Types of waste:</b> municipal solid waste, industrial waste, biomedical/healthcare waste, agricultural waste, hazardous waste, e-waste, wastewater/sewage.")

    note_section(flow, "2. Municipal Solid Waste — Treatment Methods",
        "<b>Segregation:</b> biodegradable → organic treatment; recyclable → recycling; hazardous → special treatment; reject → safe disposal.<br/>"
        "<b>Composting:</b> biological decomposition of organic waste by microorganisms under aerobic conditions; produces useful manure, reduces organic waste, improves soil properties.<br/>"
        "<b>Vermicomposting:</b> conversion of organic waste into nutrient-rich compost using earthworms (Eisenia, Eudrilus) and microorganisms.<br/>"
        "<b>Anaerobic digestion:</b> decomposition by microorganisms without oxygen; produces biogas (methane + carbon dioxide) and digestate.<br/>"
        "<b>Incineration:</b> controlled thermal treatment at high temperature with oxygen; produces heat, gases, bottom ash, fly ash; large volume reduction but needs air-pollution control.<br/>"
        "<b>Landfilling:</b> engineered sanitary landfill with leachate, landfill gas, surface water, and groundwater management systems.")

    note_section(flow, "3. Industrial Waste — Characteristics & Treatment",
        "Industrial waste comes from chemical, textile, pharmaceutical, food-processing, paper and pulp, metal, and petroleum industries. May contain organic compounds, suspended solids, oils and grease, acids and alkalis, heavy metals, dyes, toxic chemicals.<br/>"
        "<b>Physical treatment:</b> screening, sedimentation, filtration, flotation, centrifugation — remove materials without changing chemical composition.<br/>"
        "<b>Biological treatment:</b> microorganisms degrade biodegradable organic pollutants. Aerobic (activated sludge, trickling filters, aerated lagoons, rotating biological contactors) uses oxygen: organic matter + O₂ → CO₂ + H₂O + microbial biomass. Anaerobic degrades without oxygen, useful for high-strength organic wastewater.")

    note_section(flow, "4. Biomedical, Hazardous & E-Waste Treatment",
        "<b>Biomedical waste:</b> used dressings, blood-contaminated materials, sharps, laboratory waste, anatomical waste. Treatment: autoclaving (steam under pressure), incineration, chemical disinfection (chlorine compounds), shredding after disinfection.<br/>"
        "<b>Hazardous waste:</b> toxic, corrosive, flammable, reactive, infectious. Treatment: physical, chemical, biological, thermal; stabilization/solidification; secure disposal.<br/>"
        "<b>E-waste:</b> discarded computers, mobiles, TVs, printers, circuit boards. Contains copper, aluminium, gold, silver (valuable) and hazardous substances. Treatment: collection → segregation → dismantling → material recovery → recycling → safe disposal.")

    note_section(flow, "5. Role of Environmental Biotechnology in Waste Treatment",
        "Environmental biotechnology uses biological organisms or processes to treat waste. Major technologies:<br/>"
        "• Composting — organic solid waste treatment<br/>"
        "• Vermicomposting — organic waste conversion<br/>"
        "• Anaerobic digestion — biogas production<br/>"
        "• Activated sludge — wastewater treatment<br/>"
        "• Biofilters — removal of gaseous/odorous pollutants<br/>"
        "• Bioremediation — degradation/removal of pollutants<br/>"
        "• Phytoremediation — plant-based treatment of contaminated sites<br/>"
        "• Bioleaching — recovery of metals from mineral materials<br/>"
        "<b>Microbial groups:</b> bacteria, fungi, algae, archaea.")

    note_section(flow, "6. Integrated Waste Treatment & Importance",
        "Integrated waste management combines several methods: segregate waste into organic, recyclable, hazardous/special streams; organic → composting/digestion (compost/biogas); recyclable → recycling/material recovery; hazardous → specialized treatment; final disposal.<br/>"
        "<b>Importance:</b> prevents soil/water/air pollution; controls disease transmission; protects ecosystems; conserves natural resources; recovers energy and useful materials; reduces greenhouse-gas emissions; promotes sustainable development.")


def build_ebt_answer(flow):
    flow.append(Paragraph("EBT — Environmental Biotechnology", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Waste Treatment & Environmental Biotechnology", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    section(flow, "Unit-I Solid Waste Management")
    Q(flow, "Discuss impact of waste if not managed wisely.",
      "Unmanaged waste pollutes soil, water, and air; spreads diseases; releases greenhouse gases (methane from landfills); harms wildlife and marine life; contaminates groundwater through leachate; creates foul odour and attracts insects and rodents; and wastes recoverable resources and energy.")
    Q(flow, "Give difference between Hard EST and Soft EST.",
      "Hard EST (Engineering Systems Technology) refers to physical/engineering infrastructure for waste treatment — e.g., incinerators, landfills, treatment plants, machinery. Soft EST refers to non-physical approaches — policies, regulations, awareness, training, segregation practices, and management systems that support waste management.")
    Q(flow, "Write down Detailed Classification of Solid Waste.",
      "Solid waste is classified by source: municipal solid waste (household, commercial, street waste), industrial waste (manufacturing by-products), biomedical/healthcare waste (hospital waste), agricultural waste (crop residues, manure), hazardous waste (toxic, corrosive, flammable, reactive), and e-waste (electronic equipment). It can also be classified as biodegradable (organic) or non-biodegradable (plastics, metals, glass).")
    Q(flow, "Discuss impact of E–Waste on human and environment.",
      "E-waste contains valuable metals (copper, aluminium, gold, silver) but also hazardous substances (lead, mercury, cadmium, brominated flame retardants). Informal handling releases toxic fumes, contaminates soil and water, and exposes workers to health risks including respiratory, neurological, and skin disorders.")
    Q(flow, "What is Waste Hierarchy? Explain in Details.",
      "The waste hierarchy ranks waste management options from most to least preferred: (1) Prevention — reduce waste generation; (2) Reuse — use items again; (3) Recycling — convert waste into new products; (4) Recovery — recover energy/materials (composting, anaerobic digestion, incineration with energy recovery); (5) Disposal — landfilling or incineration without recovery as last resort.")
    Q(flow, "Write a note on future technologies of waste management.",
      "Future technologies include advanced bioremediation and phytoremediation, waste-to-energy conversion, smart waste bins with sensors, plasma gasification, chemical recycling of plastics, AI-based waste sorting, anaerobic digestion upgrades, and biodegradable material development.")
    Q(flow, "Discuss Elements of Solid Waste Management.",
      "Elements include waste generation, segregation at source, collection, transportation, treatment (composting, recycling, incineration, anaerobic digestion), resource recovery, and final disposal (sanitary landfill).")
    Q(flow, "Discuss present technologies of waste management.",
      "Present technologies: composting, vermicomposting, anaerobic digestion (biogas), incineration with energy recovery, sanitary landfilling with leachate/gas management, recycling facilities, activated sludge for wastewater, and bioremediation.")
    Q(flow, "Discuss factors affecting solid waste management.",
      "Factors include population growth and urbanization, waste composition, public awareness and participation, availability of infrastructure and funding, government policies and regulations, technological capacity, and economic conditions.")

    section(flow, "Unit-II Liquid Waste Management")
    Q(flow, "Write a note on Classification of Liquid Waste.",
      "Liquid waste includes domestic sewage (from households), industrial effluent (from factories), and storm sewage (rainwater runoff). It may be classified by source (domestic, industrial, agricultural) or by characteristics (organic, inorganic, toxic, pathogenic).")
    Q(flow, "Write a note on public health importance of liquid waste management.",
      "Proper liquid waste management prevents waterborne diseases (cholera, typhoid, dysentery), protects drinking water sources, controls mosquito breeding, and reduces contamination of rivers, lakes, and groundwater.")
    Q(flow, "Explain Biological Characteristics of Waste Water.",
      "Waste water contains microorganisms including bacteria (pathogenic and beneficial), viruses, protozoa, and algae. Pathogens can cause disease; beneficial microbes decompose organic matter. Biological oxygen demand (BOD) measures organic load from microbial activity.")
    Q(flow, "Explain Chemical Characteristics of Waste Water.",
      "Chemical characteristics include pH, suspended solids, dissolved solids, oils and grease, acids and alkalis, heavy metals, nutrients (nitrogen, phosphorus), and dissolved oxygen. Chemical oxygen demand (COD) measures oxygen required to oxidize organic and inorganic matter.")
    Q(flow, "Explain disposal method of liquid Waste in details.",
      "Liquid waste is treated (primary screening/sedimentation, secondary biological treatment such as activated sludge or trickling filters, tertiary disinfection) and then discharged into water bodies, reused for irrigation, or disposed through soak pits/septic tanks where sewerage is unavailable.")
    Q(flow, "Explain Sludge treatment Process in details.",
      "Sludge from wastewater treatment is thickened, digested (aerobic or anaerobic) to reduce volume and stabilize organics, dewatered (drying beds, centrifuges, filter presses), and then disposed (landfill, land application, incineration) or used as soil conditioner.")
    Q(flow, "Write a note on Characteristics and pollution profile of Storm Sewage.",
      "Storm sewage is rainwater runoff carrying street debris, oils, heavy metals, sediments, and pollutants from roads and roofs. It is usually untreated and discharged to water bodies, causing pollution; needs sedimentation tanks, oil separators, and vegetated swales for treatment.")
