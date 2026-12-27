package com.phoenix.fish.util;

import com.phoenix.fish.manager.ContractManager.TargetType;

import java.util.Locale;

/**
 * Pure contract target-matching helpers shared by {@link com.phoenix.fish.manager.ContractManager}.
 *
 * @since 1.7.2
 */
public final class ContractMatcher {

    private ContractMatcher() {
        throw new UnsupportedOperationException("Utility class — no instances");
    }

    /**
     * Returns whether a caught fish satisfies a contract target.
     *
     * @param targetType   contract target type
     * @param targetValue  contract target value
     * @param fishId       caught fish ID
     * @param fishRarity   caught fish rarity (1-5, or -1 when unknown)
     * @param weight       caught fish weight
     * @param claimed      whether the contract is already claimed
     * @param completed    whether the contract is already completed
     * @return true if the catch should advance the contract
     */
    public static boolean matches(TargetType targetType, String targetValue, String fishId,
                                  int fishRarity, double weight, boolean claimed, boolean completed) {
        if (claimed || completed || targetType == null) {
            return false;
        }
        switch (targetType) {
            case ANY:
                return true;
            case ANY_RARITY:
                int targetRarity = parseRarityValue(targetValue);
                return targetRarity > 0 && fishRarity == targetRarity;
            case FISH_ID:
                return targetValue != null && targetValue.equalsIgnoreCase(fishId);
            case WEIGHT_MILESTONE:
                double threshold = parseDouble(targetValue, 0.0);
                return weight >= threshold;
            default:
                return false;
        }
    }

    /**
     * Parses a rarity name ("common".."legendary") or numeric rarity 1-5.
     * Returns -1 when the value is unknown.
     */
    public static int parseRarityValue(String value) {
        if (value == null) return -1;
        return switch (value.toLowerCase(Locale.ROOT)) {
            case "common", "1" -> 1;
            case "uncommon", "2" -> 2;
            case "rare", "3" -> 3;
            case "epic", "4" -> 4;
            case "legendary", "5" -> 5;
            default -> -1;
        };
    }

    /**
     * Parses a double, returning {@code fallback} for null, blank or malformed input.
     */
    public static double parseDouble(String s, double fallback) {
        try {
            return Double.parseDouble(s.trim());
        } catch (Exception e) {
            return fallback;
        }
    }
}
