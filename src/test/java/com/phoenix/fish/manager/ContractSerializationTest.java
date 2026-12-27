package com.phoenix.fish.manager;

import org.bukkit.configuration.file.YamlConfiguration;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ContractSerializationTest {

    @Test
    void contractRoundTripsThroughYamlConfiguration() {
        ContractManager.Contract original = new ContractManager.Contract(
                "sea-bass-daily",
                "<gold>Catch Sea Bass",
                List.of("<gray>Line one", "<gray>Line two"),
                ContractManager.TargetType.FISH_ID,
                "sea_bass",
                10, 4, 125.5, 30,
                List.of(), 42, false);

        YamlConfiguration cfg = new YamlConfiguration();
        original.toConfig(cfg, "players.p1.contracts.0");

        ContractManager.Contract loaded = ContractManager.Contract.fromConfig(
                cfg.getConfigurationSection("players.p1.contracts.0"));

        assertNotNull(loaded);
        assertEquals(original.templateId(), loaded.templateId());
        assertEquals(original.displayName(), loaded.displayName());
        assertEquals(original.description(), loaded.description());
        assertEquals(original.targetType(), loaded.targetType());
        assertEquals(original.targetValue(), loaded.targetValue());
        assertEquals(original.amountNeeded(), loaded.amountNeeded());
        assertEquals(original.amountCaught(), loaded.amountCaught());
        assertEquals(original.rewardMoney(), loaded.rewardMoney(), 1e-9);
        assertEquals(original.rewardXp(), loaded.rewardXp());
        assertEquals(original.iconCmd(), loaded.iconCmd());
        assertFalse(loaded.claimed());
        assertFalse(loaded.isCompleted());
    }

    @Test
    void contractStateTransitionsAndLegacyFallbacksWork() {
        ContractManager.Contract contract = new ContractManager.Contract(
                "any-5", "<yellow>Daily", List.of("desc"), ContractManager.TargetType.ANY,
                "", 5, 0, 0.0, 100, List.of(), 0, false);

        ContractManager.Contract caught = contract.withCatch(3);
        assertEquals(3, caught.amountCaught());
        assertFalse(caught.isCompleted());

        ContractManager.Contract completed = caught.withCatch(10);
        assertEquals(5, completed.amountCaught()); // capped at amountNeeded
        assertTrue(completed.isCompleted());

        ContractManager.Contract claimed = completed.markClaimed();
        assertTrue(claimed.claimed());

        YamlConfiguration cfg = new YamlConfiguration();
        cfg.set("legacy.template", "");
        cfg.set("legacy.amountNeeded", 0);
        cfg.set("legacy.amountCaught", -3);
        cfg.set("legacy.targetType", "BROKEN");
        ContractManager.Contract legacy = ContractManager.Contract.fromConfig(
                cfg.getConfigurationSection("legacy"));
        assertNotNull(legacy);
        assertEquals("unknown", legacy.templateId());
        assertEquals("<yellow>Daily Contract", legacy.displayName());
        assertEquals(List.of("<gray>Catch target fish."), legacy.description());
        assertEquals(ContractManager.TargetType.ANY, legacy.targetType());
        assertEquals(1, legacy.amountNeeded());
        assertEquals(0, legacy.amountCaught());
    }

    @Test
    void parseRangeHandlesScalarMapBlockAndInvalidBounds() throws Exception {
        YamlConfiguration cfg = new YamlConfiguration();
        cfg.loadFromString("""
                scalar: 7
                map-range:
                  min: 12
                  max: 20
                reversed:
                  min: 9
                  max: 3
                """);

        ContractManager.Range scalar = ContractManager.parseRange(cfg, "scalar", 1, 1);
        assertEquals(7, scalar.min());
        assertEquals(7, scalar.max());

        ContractManager.Range mapRange = ContractManager.parseRange(cfg, "map-range", 1, 1);
        assertEquals(12, mapRange.min());
        assertEquals(20, mapRange.max());

        ContractManager.Range reversed = ContractManager.parseRange(cfg, "reversed", 1, 1);
        assertEquals(3, reversed.min());
        assertEquals(9, reversed.max());

        ContractManager.Range defaults = ContractManager.parseRange(cfg, "missing", 2, 5);
        assertEquals(2, defaults.min());
        assertEquals(5, defaults.max());
    }

    @Test
    void fixedRangeRollReturnsFixedValue() {
        ContractManager.Range fixed = new ContractManager.Range(4, 4);
        assertEquals(4, fixed.roll(java.util.concurrent.ThreadLocalRandom.current()));
        assertEquals(4.0, fixed.rollDouble(java.util.concurrent.ThreadLocalRandom.current()), 1e-9);
    }
}
