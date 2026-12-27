package com.phoenix.fish.util;

/**
 * Pure dynamic-market multiplier formulas.
 *
 * <p>Extracted from {@link com.phoenix.fish.manager.MarketManager} so decay
 * and hourly recovery can be unit-tested without a running Minecraft server.</p>
 *
 * @since 1.7.2
 */
public final class MarketMath {

    private MarketMath() {
        throw new UnsupportedOperationException("Utility class — no instances");
    }

    /**
     * Applies per-sale decay to a price multiplier, clamped to the configured
     * minimum multiplier.
     */
    public static double applyDecay(double current, int amountSold, double decayRate, double minMultiplier) {
        double result = current;
        for (int i = 0; i < amountSold; i++) {
            result *= decayRate;
        }
        return Math.max(minMultiplier, result);
    }

    /**
     * Recovers a price multiplier toward 1.0 for each elapsed hour, then
     * clamps the result to [0.1, maxMultiplier].
     */
    public static double applyRecovery(double current, long hoursPassed, double recoveryRate,
                                       double maxMultiplier) {
        double result = current;
        for (long h = 0; h < hoursPassed; h++) {
            if (result < 1.0) {
                result += recoveryRate;
                if (result > 1.0) result = 1.0;
            } else if (result > 1.0) {
                result -= recoveryRate;
                if (result < 1.0) result = 1.0;
            }
        }
        return Math.min(maxMultiplier, Math.max(0.1, result));
    }
}
