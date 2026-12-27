package com.phoenix.fish.data;

import com.phoenix.fish.manager.SkillManager;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class FishingDataTest {

    @BeforeEach
    void resetStaticCaches() {
        FishingData.invalidateXpCache();
        FishingData.invalidateMaxSkillLevelCache();
    }

    @Test
    void constructorClampsInvalidValuesAndCopiesDiscoveredFish() {
        UUID uuid = UUID.randomUUID();
        Set<String> discovered = Set.of("cod", "salmon");
        FishingData data = new FishingData(uuid, -10, 0, -5, discovered,
                -2, -1, 9, -3, 3, -12.5, -4, 0, -7);

        assertEquals(uuid, data.getUuid());
        assertEquals(0, data.getCurrentXp());
        assertEquals(1, data.getCurrentLevel());
        assertEquals(0, data.getTotalXp());
        assertEquals(0, data.getCraftingXp());
        assertEquals(1, data.getCraftingLevel());
        assertEquals(0, data.getTotalCraftingXp());
        assertEquals(0, data.getSkillPoints());
        assertEquals(0, data.getFastCatcher());
        assertEquals(5, data.getMasterHunter()); // default max level is 5
        assertEquals(0, data.getDoubleCatch());
        assertEquals(3, data.getLuckyBait());
        assertEquals(0.0, data.getBalance());
        assertEquals(Set.of("cod", "salmon"), data.getDiscoveredFish());
        assertTrue(data.hasDiscovered("cod"));
        assertFalse(data.discoverFish("cod")); // already discovered
        assertTrue(data.discoverFish("pufferfish"));
    }

    @Test
    void xpAndLevelUpUseHundredXpPerLevelFormula() {
        FishingData data = new FishingData();
        data.addXp(350);

        int leveled = data.checkAllLevelUps();

        assertEquals(2, leveled);
        assertEquals(3, data.getCurrentLevel());
        assertEquals(50, data.getCurrentXp());
        assertEquals(350, data.getTotalXp());
        assertEquals(2, data.getSkillPoints());
        assertFalse(data.checkLevelUp()); // 50 < 300 needed at level 3
    }

    @Test
    void singleLevelUpConsumesCurrentLevelCostAndGrantsPoint() {
        FishingData data = new FishingData();
        data.addXp(150);

        assertTrue(data.checkLevelUp());
        assertEquals(2, data.getCurrentLevel());
        assertEquals(50, data.getCurrentXp());
        assertEquals(1, data.getSkillPoints());
    }

    @Test
    void skillUpgradeSpendsOnePointAndRespectsMaxAndUnknownSkills() {
        FishingData data = new FishingData();
        data.setMaxSkillLevel(3);
        data.setSkillPoints(30);

        for (String skill : SkillManager.getAllSkillIds()) {
            assertTrue(data.tryUpgradeSkill(skill, 3));
            assertTrue(data.tryUpgradeSkill(skill, 3));
            assertEquals(2, data.getSkillLevel(skill));
            assertTrue(data.tryUpgradeSkill(skill, 3));
            assertEquals(3, data.getSkillLevel(skill));
            assertFalse(data.tryUpgradeSkill(skill, 3)); // at max, no point spent
        }
        assertEquals(9, data.getSkillPoints()); // 30 - 7*3
    }

    @Test
    void skillUpgradeReturnsFalseAtMaxOrWithoutPoints() {
        FishingData data = new FishingData();
        data.setMaxSkillLevel(2);
        data.setSkillPoints(1);

        assertTrue(data.tryUpgradeSkill("fast", 2));
        assertEquals(1, data.getSkillLevel("fast"));
        assertEquals(0, data.getSkillPoints());
        assertFalse(data.tryUpgradeSkill("fast", 2)); // no points
        assertFalse(data.tryUpgradeSkill("unknown", 2));
        assertEquals(1, data.getSkillLevel("fast"));
        assertEquals(0, data.getSkillLevel("unknown"));

        data.setSkillPoints(5);
        assertTrue(data.tryUpgradeSkill("fast", 2));
        assertEquals(2, data.getSkillLevel("fast"));
        assertEquals(4, data.getSkillPoints());
        assertFalse(data.tryUpgradeSkill("fast", 2)); // maxed
        assertEquals(4, data.getSkillPoints());
    }

    @Test
    void respecRefundsAllSevenSkills() {
        FishingData data = new FishingData();
        data.setMaxSkillLevel(10);
        data.setFastCatcher(1);
        data.setMasterHunter(2);
        data.setDoubleCatch(1);
        data.setLuckyBait(3);
        data.setBigCatch(2);
        data.setLuckyCast(1);
        data.setStamina(4);
        data.setSkillPoints(2);

        int refunded = data.respecAllSkills();

        assertEquals(14, refunded);
        assertEquals(16, data.getSkillPoints());
        for (String skill : SkillManager.getAllSkillIds()) {
            assertEquals(0, data.getSkillLevel(skill));
        }
    }

    @Test
    void balanceOperationsEnforcePositiveAmountsAndSufficientFunds() {
        FishingData data = new FishingData();
        data.addBalance(100.0);
        data.addBalance(-50.0);
        assertEquals(100.0, data.getBalance());

        assertFalse(data.withdrawBalance(100.01));
        assertEquals(100.0, data.getBalance());

        assertTrue(data.withdrawBalance(40.0));
        assertEquals(60.0, data.getBalance());

        assertFalse(data.withdrawBalance(0.0));
        assertFalse(data.withdrawBalance(-1.0));
        assertEquals(60.0, data.getBalance());
    }

    @Test
    void craftingLevelUpsUseFallbackFormulaWithoutPlugin() {
        FishingData data = new FishingData();
        assertEquals(100, data.getCraftingXpRequired());

        data.setCraftingLevel(3);
        assertEquals(300, data.getCraftingXpRequired());

        data.addCraftingXp(350);
        data.setCraftingLevel(1);
        int leveled = data.checkAllCraftingLevelUps();

        assertEquals(2, leveled); // 350 - 100 = 250 -> level 2; 250 - 200 = 50 -> level 3
        assertEquals(3, data.getCraftingLevel());
        assertEquals(50, data.getCraftingXp());
        assertEquals(350, data.getTotalCraftingXp());
    }

    @Test
    void mergeTransientFromKeepsSkillsCountersAndMonotonicStats() {
        FishingData main = new FishingData();
        main.setMaxSkillLevel(5);
        main.setFastCatcher(3);
        main.setBigCatch(4);
        main.setTotalCatches(5);
        main.setMutationCount(1);
        main.setTotalEarnings(10.0);
        main.setBiggestWeight(2.0);
        main.setBiggestFishName("cod");
        main.setRarestCatchRarity(2);
        main.setBestStreak(3);

        FishingData temp = new FishingData();
        temp.setMaxSkillLevel(5);
        temp.setFastCatcher(4);
        temp.setBigCatch(4);
        temp.setTotalCatches(4);
        temp.setMutationCount(2);
        temp.setTotalEarnings(5.0);
        temp.setBiggestWeight(3.5);
        temp.setBiggestFishName("salmon");
        temp.setRarestCatchRarity(4);
        temp.setBestStreak(6);

        main.mergeTransientFrom(temp);

        assertEquals(5, main.getFastCatcher()); // additive, clamped to max 5
        assertEquals(5, main.getBigCatch()); // additive, clamped to max 5
        assertEquals(9, main.getTotalCatches());
        assertEquals(3, main.getMutationCount());
        assertEquals(15.0, main.getTotalEarnings());
        assertEquals(3.5, main.getBiggestWeight());
        assertEquals("salmon", main.getBiggestFishName());
        assertEquals(4, main.getRarestCatchRarity());
        assertEquals(6, main.getBestStreak());
    }
}
