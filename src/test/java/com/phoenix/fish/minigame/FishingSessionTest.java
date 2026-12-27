package com.phoenix.fish.minigame;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class FishingSessionTest {

    @Test
    void constructorClampsProgressAndTensionToValidRange() {
        FishingSession low = new FishingSession(0, 10, -5.0, -10.0);
        assertEquals(0.0, low.getProgress());
        assertEquals(0.0, low.getTension());

        FishingSession high = new FishingSession(5, 20, 120.0, 150.0);
        assertEquals(100.0, high.getProgress());
        assertEquals(100.0, high.getTension());
    }

    @Test
    void settersClampProgressAndTension() {
        FishingSession session = new FishingSession(2, 4, 50.0, 50.0);
        session.setProgress(33.5);
        session.setTension(77.25);
        assertEquals(33.5, session.getProgress());
        assertEquals(77.25, session.getTension());

        session.setProgress(-1.0);
        session.setTension(-0.5);
        assertEquals(0.0, session.getProgress());
        assertEquals(0.0, session.getTension());

        session.setProgress(101.0);
        session.setTension(101.0);
        assertEquals(100.0, session.getProgress());
        assertEquals(100.0, session.getTension());
    }

    @Test
    void updatesPositionsAndLastPullTick() {
        FishingSession session = new FishingSession(1, 2, 0.0, 0.0);
        session.setPlayerBarCenter(12);
        session.setFishPosition(18);
        session.setLastPullTick(123_456L);

        assertEquals(12, session.getPlayerBarCenter());
        assertEquals(18, session.getFishPosition());
        assertEquals(123_456L, session.getLastPullTick());
    }
}
