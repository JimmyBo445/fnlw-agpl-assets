# 5.13: which items of the MakeHuman AGPL master pack go in (and which slot). Left out: anatomy pieces, copies of famous
# characters/brands, real guns and weapons, underwear-only items, body parts that aren't clothes, very heavy models.
SKIP = set('''assassins_creed_jacket classic_wonder_woman_boots classic_wonder_woman_suit classic_wonder_woman_tiara classic_wonder_woman_vambraces
vader_boots vader_cape_raw vader_cape_readymade vader_gizmo01 vader_gizmo02 vader_gizmo03 vader_gizmo04 vader_gloves vader_robe vader_shoulderpad
starship_uniform_blue starship_uniform_boots_originally_by_sculletto starship_uniform_female_trek_style_blue_science starship_uniform_female_trek_style_command_gold
starship_uniform_female_trek_style_security_red starship_uniform_gold starship_uniform_green_capt_shirt starship_uniform_male_trek_style_science_blue
starship_uniform_male_trek_style_shirt_red starship_uniform_male_trek_style_trousers starship_uniform_originally_by_sculletto starship_uniform_trek_style_shirt_command_gold
superman_tshirt jade_custommortal_kombat jadegloves jademask jadeskirt jadesocks jadeweapon jadehair houndoomhorns houndoomitems houndoomitemsknees vulpixtail vulpixhairculpixhead
torielcloth2 torielhorns homestuck_horns lucoaquetzalcoatl_horns princess_diaries_gown1 team_usa_leotard_2016 vocaloid_armwarmers harveylucille harveyluciferscapev1 harveylucifersshirtv2
steam_deckfan_made dragunovsvd l1a1 m1911a1 m195172 pso1 dagger hammer short_bow pivy_weapon
female_pubic_hair_brazilian_one panty_pink panty_pink_shifted panty_string panty_string_2 string string_4 bra_string tiny_bikini_slip lingerie_armsleeve01 lingerie_armsleeve02
lingerie_stocking01 lingerie_stocking02 slave_collar_chain slave_collar_full_metal slave_girl_metal_bra slave_outfit minoan_slave_one jesusrag
fingernails_female_natural female_toenails toenails_female_dark_red_natural its_a_tongue nose_cartilage nose_cartilage_bodyparts3d scalp alpha7_ears alpha7_head_topology akmbase
anatomically_realistic_skull rope flag potplant_thirsty_daisy windupkey peto_con_identificacin_de_la_orden_bib_with_order_identification chain_mail_headdress_one
anime_hair_test exampletest_of_blender_particles_hair mermaid_seaweed_hair_and_dolphin_tail bikini_a1_slip bikini_a1_bra generic_bikini_bra'''.split())
RENAME = {'ronda_rousey_blonde_corn_rows': 'Blonde cornrows', 'princess_irulan_blonde_wig': 'Long blonde wig', 'junglebookhair': 'Jungle mop',
          'luchador_mask': 'Luchador mask', 'wrestling_suit': 'Wrestling singlet', 'mmafighting_gloves': 'MMA gloves', 'muay_thai_ankle_support': 'Ankle supports',
          'gi_one': 'Martial arts gi', 'bag_on_head': 'Bag on the head'}
def slot(n):
    import re
    s = n.lower()
    if re.search(r'boot|shoe|sandal|balletflat|maryjane|heels|clog|nvarr|topboots|socks', s): return 'shoes'
    if re.search(r'glove|gaunlet|vambrace|armwarmer|armsleeve', s): return 'gloves'
    if re.search(r'hat|helmet|cap\b|_cap|bonnet|mask|glass|beard|moustache|horns|headdress|head_cover|hijab|veil|wimple|piercing|earring|collar|fangs|fez|ushanka|bag_on_head|tiara|headflower|bow1|scarf|septum|crown|ears|covering|ring', s): return 'head'
    if re.search(r'pants|jeans|trousers|skirt|shorts|tights|stocking|pantyhose|braces|greves|bottoms|leg_outfit|ankle_support', s): return 'bottom'
    if re.search(r'shirt|blouse|top|vest|bra\b|bodice|jacket|cardigan|sweater|tunic|poncho|cape|corset', s): return 'top'
    return 'outfit'
