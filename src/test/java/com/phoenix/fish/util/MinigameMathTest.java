package com.phoenix.fish.util;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MinigameMathTest {

    @Test
    void barCenterMovesWithPullAndClampsToArea() {
        assertEquals(11, MinigameMath.nextPlayerBarCenter(10, true, 30));
        assertEquals(9, MinigameMath.nextPlayerBarCenter(10, false, 30));
        assertEquals(0, MinigameMath.nextPlayerBarCenter(0, false, 30));
        assertEquals(30, MinigameMath.nextPlayerBarCenter(30, true, 30));
    }

    @Test
    void fishPositionMovesOnlyWhenMovingAndClampsToArea() {
        assertEquals(12, MinigameMath.nextFishPosition(10, true, 2, true, 30));
        assertEquals(8, MinigameMath.nextFishPosition(10, true, 2, false, 30));
        assertEquals(10, MinigameMath.nextFishPosition(10, false, 2, true, 30));
        assertEquals(30, MinigameMath.nextFishPosition(29, true, 2, true, 30));
        assertEquals(0, MinigameMath.nextFishPosition(1, true, 2, false, 30));
    }

    @Test
    void hittingUsesInclusiveRodWidth() {
        assertTrue(MinigameMath.isHitting(10, 10, 2));
        assertTrue(MinigameMath.isHitting(10, 12, 2));
        assertTrue(MinigameMath.isHitting(12, 10, 2));
        assertFalse(MinigameMath.isHitting(10, 13, 2));
    }

    @Test
    void progressIncreasesOnlyWhileHittingAndClampsToHundred() {
        assertEquals(60.0, MinigameMath.nextProgress(50.0, true, 10.0), 1e-9);
        assertEquals(50.0, MinigameMath.nextProgress(50.0, false, 10.0), 1e-9);
        assertEquals(100.0, MinigameMath.nextProgress(95.0, true, 10.0), 1e-9);
        assertEquals(0.0, MinigameMath.nextProgress(-5.0, false, 10.0), 1e-9);
    }

    @Test
    void tensionDecreasesWhileHittingAndIncreasesByFightStrengthWhenMissing() {
        assertEquals(37.0, MinigameMath.nextTension(40.0, true, 3.0, 1.2, 2.0, 100.0), 1e-9);
        assertEquals(0.0, MinigameMath.nextTension(1.0, true, 3.0, 1.2, 2.0, 100.0), 1e-9);
        assertEquals(42.4, MinigameMath.nextTension(40.0, false, 3.0, 1.2, 2.0, 100.0), 1e-9);
        assertEquals(80.0, MinigameMath.nextTension(79.0, false, 3.0, 5.0, 2.0, 80.0), 1e-9);
    }
}
