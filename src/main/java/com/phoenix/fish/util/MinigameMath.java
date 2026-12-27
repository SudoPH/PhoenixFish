package com.phoenix.fish.util;

/**
 * Pure minigame movement/progress/tension formulas.
 *
 * <p>Extracted from {@link com.phoenix.fish.minigame.MinigameTask} so the
 * gameplay math can be unit-tested without a running Minecraft server.</p>
 *
 * @since 1.7.2
 */
public final class MinigameMath {

    private MinigameMath() {
        throw new UnsupportedOperationException("Utility class — no instances");
    }

    /**
     * Clamps a bar/fish position to the playable area.
     */
    public static int clampPosition(int position, int areaWidth) {
        return Math.max(0, Math.min(areaWidth, position));
    }

    /**
     * Computes the next player bar center: pulling moves right (+1),
     * releasing moves left (-1), then clamps to the area.
     */
    public static int nextPlayerBarCenter(int currentCenter, boolean isPulling, int areaWidth) {
        return clampPosition(currentCenter + (isPulling ? 1 : -1), areaWidth);
    }

    /**
     * Computes the next fish position. The fish only moves when {@code moves}
     * is true, in the given direction, then clamps to the area.
     */
    public static int nextFishPosition(int fishPosition, boolean moves, int moveDistance,
                                       boolean movePositive, int areaWidth) {
        int next = fishPosition;
        if (moves) {
            next += movePositive ? moveDistance : -moveDistance;
        }
        return clampPosition(next, areaWidth);
    }

    /**
     * Returns whether the player's rod bar overlaps the fish.
     */
    public static boolean isHitting(int playerBarCenter, int fishPosition, int effectiveRodWidth) {
        return Math.abs(playerBarCenter - fishPosition) <= effectiveRodWidth;
    }

    /**
     * Computes the next progress value (0-100). Progress only increases while
     * the bar is hitting the fish.
     */
    public static double nextProgress(double progress, boolean isHitting, double progressRate) {
        double next = isHitting ? progress + progressRate : progress;
        return Math.max(0.0, Math.min(100.0, next));
    }

    /**
     * Computes the next line tension (0 to {@code tensionCap}). Tension drops
     * while hitting and rises by {@code increaseRate * fightStrength} while
     * missing the fish.
     */
    public static double nextTension(double tension, boolean isHitting, double decreaseRate,
                                     double increaseRate, double fightStrength, double tensionCap) {
        double next = isHitting
                ? tension - decreaseRate
                : tension + (increaseRate * fightStrength);
        return Math.max(0.0, Math.min(tensionCap, next));
    }
}
