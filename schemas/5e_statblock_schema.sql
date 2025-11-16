-- D&D 5e Monster Stat Block Database Schema
-- PostgreSQL with JSONB support (hybrid normalized + document store)

-- ============================================================================
-- CORE TABLES
-- ============================================================================

CREATE TABLE monsters (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    size VARCHAR(20) CHECK (size IN ('Tiny', 'Small', 'Medium', 'Large', 'Huge', 'Gargantuan')),
    type VARCHAR(100) NOT NULL, -- e.g., "Fiend (Demon)"
    alignment VARCHAR(100),

    -- Core stats
    ac_value INTEGER NOT NULL,
    ac_source VARCHAR(100), -- e.g., "natural armor"
    hp_average INTEGER NOT NULL,
    hp_formula VARCHAR(50), -- e.g., "12d10 + 60"

    -- Speed (stored as JSONB for flexibility)
    speed JSONB NOT NULL, -- {"walk": 30, "fly": 60, "hover": false}

    -- Ability scores
    str_score INTEGER NOT NULL,
    str_modifier INTEGER NOT NULL,
    dex_score INTEGER NOT NULL,
    dex_modifier INTEGER NOT NULL,
    con_score INTEGER NOT NULL,
    con_modifier INTEGER NOT NULL,
    int_score INTEGER NOT NULL,
    int_modifier INTEGER NOT NULL,
    wis_score INTEGER NOT NULL,
    wis_modifier INTEGER NOT NULL,
    cha_score INTEGER NOT NULL,
    cha_modifier INTEGER NOT NULL,

    -- Saving throws (nullable - only proficient saves)
    save_str INTEGER,
    save_dex INTEGER,
    save_con INTEGER,
    save_int INTEGER,
    save_wis INTEGER,
    save_cha INTEGER,

    -- Challenge rating
    cr NUMERIC(4,2) NOT NULL, -- e.g., 8.00, 0.25, 0.125
    xp INTEGER NOT NULL,
    proficiency_bonus INTEGER NOT NULL,

    -- Senses (store as JSONB for flexibility)
    senses JSONB, -- {"darkvision": 120, "passive_perception": 19}

    -- Source information
    source_book VARCHAR(255),
    source_page INTEGER,
    source_url TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Full text search
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(name, '') || ' ' || coalesce(type, '') || ' ' || coalesce(source_book, ''))
    ) STORED
);

CREATE INDEX idx_monsters_name ON monsters(name);
CREATE INDEX idx_monsters_type ON monsters(type);
CREATE INDEX idx_monsters_cr ON monsters(cr);
CREATE INDEX idx_monsters_size ON monsters(size);
CREATE INDEX idx_monsters_search ON monsters USING GIN(search_vector);
CREATE INDEX idx_monsters_speed ON monsters USING GIN(speed);
CREATE INDEX idx_monsters_senses ON monsters USING GIN(senses);

-- ============================================================================
-- NORMALIZED RELATIONSHIP TABLES
-- ============================================================================

CREATE TABLE monster_skills (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    skill VARCHAR(50) NOT NULL, -- e.g., "perception", "stealth"
    bonus INTEGER NOT NULL,
    UNIQUE(monster_id, skill)
);

CREATE INDEX idx_monster_skills_monster ON monster_skills(monster_id);

CREATE TABLE monster_damage_modifiers (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    modifier_type VARCHAR(20) NOT NULL CHECK (modifier_type IN ('resistance', 'immunity', 'vulnerability')),
    damage_type TEXT NOT NULL, -- e.g., "fire", "bludgeoning, piercing, and slashing from nonmagical attacks"
    UNIQUE(monster_id, modifier_type, damage_type)
);

CREATE INDEX idx_monster_damage_modifiers_monster ON monster_damage_modifiers(monster_id);

CREATE TABLE monster_condition_immunities (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    condition VARCHAR(50) NOT NULL, -- e.g., "poisoned", "charmed"
    UNIQUE(monster_id, condition)
);

CREATE INDEX idx_monster_condition_immunities_monster ON monster_condition_immunities(monster_id);

CREATE TABLE monster_languages (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    language TEXT NOT NULL, -- Can include qualifiers like "understands Common but can't speak"
    UNIQUE(monster_id, language)
);

CREATE INDEX idx_monster_languages_monster ON monster_languages(monster_id);

-- ============================================================================
-- ABILITIES TABLES (Traits, Actions, etc.)
-- ============================================================================

CREATE TABLE monster_traits (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0, -- Preserve order from source

    -- Optional structured data for common traits
    is_legendary_resistance BOOLEAN DEFAULT FALSE,
    legendary_resistance_uses INTEGER, -- e.g., 3/Day

    UNIQUE(monster_id, name)
);

CREATE INDEX idx_monster_traits_monster ON monster_traits(monster_id);

CREATE TABLE monster_actions (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,

    -- Structured attack data (nullable for non-attack actions)
    attack_type VARCHAR(20) CHECK (attack_type IN ('melee_weapon', 'ranged_weapon', 'melee_spell', 'ranged_spell', 'save', 'other')),
    to_hit INTEGER, -- Attack bonus
    reach INTEGER, -- Reach in feet
    range_normal INTEGER, -- Normal range in feet
    range_long INTEGER, -- Long range in feet
    save_dc INTEGER,
    save_ability VARCHAR(3) CHECK (save_ability IN ('str', 'dex', 'con', 'int', 'wis', 'cha')),

    -- Damage as JSONB array for multiple damage types
    damage JSONB, -- [{"average": 12, "formula": "2d6+5", "type": "piercing"}]

    -- Recharge
    recharge VARCHAR(20), -- e.g., "5-6", "short or long rest"

    UNIQUE(monster_id, name)
);

CREATE INDEX idx_monster_actions_monster ON monster_actions(monster_id);
CREATE INDEX idx_monster_actions_damage ON monster_actions USING GIN(damage);

CREATE TABLE monster_bonus_actions (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,
    UNIQUE(monster_id, name)
);

CREATE INDEX idx_monster_bonus_actions_monster ON monster_bonus_actions(monster_id);

CREATE TABLE monster_reactions (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,
    UNIQUE(monster_id, name)
);

CREATE INDEX idx_monster_reactions_monster ON monster_reactions(monster_id);

CREATE TABLE monster_legendary_actions (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,

    -- Header info (stored once per monster)
    action_count INTEGER, -- e.g., 3 legendary actions per round
    description TEXT, -- Rules text

    -- Individual legendary action
    name VARCHAR(255) NOT NULL,
    cost INTEGER DEFAULT 1, -- Cost in legendary actions
    action_description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,

    UNIQUE(monster_id, name)
);

CREATE INDEX idx_monster_legendary_actions_monster ON monster_legendary_actions(monster_id);

CREATE TABLE monster_lair_actions (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,

    -- Lair description (store once)
    lair_description TEXT,
    lair_cr NUMERIC(4,2), -- CR when in lair
    initiative INTEGER DEFAULT 20,

    -- Individual lair action
    description TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0
);

CREATE INDEX idx_monster_lair_actions_monster ON monster_lair_actions(monster_id);

CREATE TABLE monster_regional_effects (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    description TEXT, -- Overall description
    effect TEXT NOT NULL, -- Individual effect
    sort_order INTEGER DEFAULT 0
);

CREATE INDEX idx_monster_regional_effects_monster ON monster_regional_effects(monster_id);

-- ============================================================================
-- SPELLCASTING
-- ============================================================================

CREATE TABLE monster_spellcasting (
    id SERIAL PRIMARY KEY,
    monster_id INTEGER NOT NULL REFERENCES monsters(id) ON DELETE CASCADE,
    ability VARCHAR(3) CHECK (ability IN ('int', 'wis', 'cha')),
    save_dc INTEGER,
    spell_attack INTEGER,
    components_required VARCHAR(10)[], -- e.g., ['V', 'S']

    -- Spell lists as JSONB for flexibility
    spells JSONB, -- {"at_will": ["detect magic"], "3_per_day": ["dispel magic"], ...}

    UNIQUE(monster_id)
);

CREATE INDEX idx_monster_spellcasting_monster ON monster_spellcasting(monster_id);
CREATE INDEX idx_monster_spellcasting_spells ON monster_spellcasting USING GIN(spells);

-- ============================================================================
-- VIEWS FOR CONVENIENT QUERYING
-- ============================================================================

CREATE VIEW monsters_full AS
SELECT
    m.*,
    json_agg(DISTINCT jsonb_build_object('skill', ms.skill, 'bonus', ms.bonus)) FILTER (WHERE ms.id IS NOT NULL) as skills,
    json_agg(DISTINCT jsonb_build_object('type', mdm.modifier_type, 'damage_type', mdm.damage_type)) FILTER (WHERE mdm.id IS NOT NULL) as damage_modifiers,
    json_agg(DISTINCT mci.condition) FILTER (WHERE mci.id IS NOT NULL) as condition_immunities,
    json_agg(DISTINCT ml.language) FILTER (WHERE ml.id IS NOT NULL) as languages,
    json_agg(DISTINCT jsonb_build_object('name', mt.name, 'description', mt.description) ORDER BY mt.sort_order) FILTER (WHERE mt.id IS NOT NULL) as traits,
    json_agg(DISTINCT jsonb_build_object('name', ma.name, 'description', ma.description, 'attack_type', ma.attack_type, 'to_hit', ma.to_hit, 'damage', ma.damage) ORDER BY ma.sort_order) FILTER (WHERE ma.id IS NOT NULL) as actions
FROM monsters m
LEFT JOIN monster_skills ms ON m.id = ms.monster_id
LEFT JOIN monster_damage_modifiers mdm ON m.id = mdm.monster_id
LEFT JOIN monster_condition_immunities mci ON m.id = mci.monster_id
LEFT JOIN monster_languages ml ON m.id = ml.monster_id
LEFT JOIN monster_traits mt ON m.id = mt.monster_id
LEFT JOIN monster_actions ma ON m.id = ma.monster_id
GROUP BY m.id;

-- ============================================================================
-- EXAMPLE QUERIES
-- ============================================================================

-- Find all CR 8 demons
-- SELECT * FROM monsters WHERE type LIKE '%Demon%' AND cr = 8;

-- Find all monsters with legendary actions
-- SELECT DISTINCT m.* FROM monsters m
-- JOIN monster_legendary_actions mla ON m.id = mla.monster_id;

-- Find all monsters with fire immunity
-- SELECT DISTINCT m.* FROM monsters m
-- JOIN monster_damage_modifiers mdm ON m.id = mdm.monster_id
-- WHERE mdm.modifier_type = 'immunity' AND mdm.damage_type LIKE '%fire%';

-- Full text search
-- SELECT * FROM monsters WHERE search_vector @@ to_tsquery('english', 'chimera & demon');

-- Get complete stat block (denormalized)
-- SELECT * FROM monsters_full WHERE name = 'Abyssal Chimera';
