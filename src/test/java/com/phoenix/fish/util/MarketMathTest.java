package com.phoenix.fish.util;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class MarketMathTest {

    @Test
    void decayMultipliesPerSaleAndClampsToMinimum() {
        assertEquals(0.97, MarketMath.applyDecay(1.0, 1, 0.97, 0.3), 1e-9);
        assertEquals(0.9409, MarketMath.applyDecay(1.0, 2, 0.97, 0.3), 1e-9);
        assertEquals(0.3, MarketMath.applyDecay(1.0, 100, 0.97, 0.3), 1e-9);
        assertEquals(0.8, MarketMath.applyDecay(0.8, 0, 0.97, 0.3), 1e-9);
        assertEquals(0.6, MarketMath.applyDecay(0.5, 0, 0.97, 0.6), 1e-9);
    }

    @Test
    void recoveryMovesTowardOneAndClampsToBounds() {
        assertEquals(0.6, MarketMath.applyRecovery(0.5, 10, 0.01, 1.5), 1e-9);
        assertEquals(1.35, MarketMath.applyRecovery(1.4, 5, 0.01, 1.5), 1e-9);
        assertEquals(1.0, MarketMath.applyRecovery(0.99, 2, 0.01, 1.5), 1e-9);
        assertEquals(1.0, MarketMath.applyRecovery(1.0, 5, 0.01, 1.5), 1e-9);
        assertEquals(1.5, MarketMath.applyRecovery(2.0, 1, 0.01, 1.5), 1e-9);
        assertEquals(0.1, MarketMath.applyRecovery(0.01, 1, 0.01, 1.5), 1e-9);
        assertEquals(0.75, MarketMath.applyRecovery(0.75, 0, 0.01, 1.5), 1e-9);
    }
}
