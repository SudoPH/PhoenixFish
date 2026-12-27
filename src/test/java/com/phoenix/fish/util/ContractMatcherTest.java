package com.phoenix.fish.util;

import com.phoenix.fish.manager.ContractManager.TargetType;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ContractMatcherTest {

    @Test
    void anyTargetMatchesAnyCatchUnlessClaimedOrCompleted() {
        assertTrue(ContractMatcher.matches(TargetType.ANY, "", "cod", 1, 1.0, false, false));
        assertTrue(ContractMatcher.matches(TargetType.ANY, null, "anything", -1, 0.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.ANY, "", "cod", 1, 1.0, true, false));
        assertFalse(ContractMatcher.matches(TargetType.ANY, "", "cod", 1, 1.0, false, true));
        assertFalse(ContractMatcher.matches(null, "", "cod", 1, 1.0, false, false));
    }

    @Test
    void rarityTargetAcceptsNamesAndNumbersAndRejectsUnknown() {
        assertTrue(ContractMatcher.matches(TargetType.ANY_RARITY, "rare", "cod", 3, 1.0, false, false));
        assertTrue(ContractMatcher.matches(TargetType.ANY_RARITY, "5", "cod", 5, 1.0, false, false));
        assertTrue(ContractMatcher.matches(TargetType.ANY_RARITY, "Legendary", "cod", 5, 1.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.ANY_RARITY, "rare", "cod", 2, 1.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.ANY_RARITY, "mythic", "cod", 3, 1.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.ANY_RARITY, "0", "cod", 0, 1.0, false, false));
        assertEquals(-1, ContractMatcher.parseRarityValue(null));
    }

    @Test
    void fishIdTargetIsCaseInsensitive() {
        assertTrue(ContractMatcher.matches(TargetType.FISH_ID, "Sea_Bass", "sea_bass", 1, 1.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.FISH_ID, "sea_bass", "cod", 1, 1.0, false, false));
        assertFalse(ContractMatcher.matches(TargetType.FISH_ID, null, "cod", 1, 1.0, false, false));
    }

    @Test
    void weightMilestoneIsInclusiveAndMalformedFallsBackToZero() {
        assertTrue(ContractMatcher.matches(TargetType.WEIGHT_MILESTONE, "2.5", "cod", 1, 2.5, false, false));
        assertTrue(ContractMatcher.matches(TargetType.WEIGHT_MILESTONE, "2.5", "cod", 1, 2.6, false, false));
        assertFalse(ContractMatcher.matches(TargetType.WEIGHT_MILESTONE, "2.5", "cod", 1, 2.49, false, false));
        assertTrue(ContractMatcher.matches(TargetType.WEIGHT_MILESTONE, "not-a-number", "cod", 1, 0.1, false, false));
        assertEquals(4.5, ContractMatcher.parseDouble(" 4.5 ", 0.0), 1e-9);
        assertEquals(7.0, ContractMatcher.parseDouble(null, 7.0), 1e-9);
    }
}
