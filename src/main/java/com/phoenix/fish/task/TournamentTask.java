package com.phoenix.fish.task;

import com.phoenix.fish.PhoenixFish;

/**
 * One-second heartbeat of an active tournament. No longer extends
 * BukkitRunnable — {@code TournamentManager} drives it through
 * {@link com.phoenix.fish.util.SchedulerUtil} so it works on both Paper and
 * Folia (global region scheduler).
 */
public class TournamentTask {

    private final PhoenixFish plugin;
    private final double totalSeconds;
    private volatile int secondsLeft;

    public TournamentTask(PhoenixFish plugin, int minutes) {
        this.plugin = plugin;
        this.totalSeconds = minutes * 60.0;
        this.secondsLeft = minutes * 60;
    }

    /**
     * Advance one second.
     *
     * @return true when the tournament is still running, false when it ended
     *         (the manager cancels its task handle on false)
     */
    public boolean tick() {
        if (!plugin.getTournamentManager().isActive()) {
            return false;
        }

        if (secondsLeft <= 0) {
            plugin.getTournamentManager().stop(true);
            return false;
        }

        secondsLeft--;

        if (secondsLeft % 5 == 0) {
            var bossBar = plugin.getTournamentManager().getBossBar();
            if (bossBar != null) {
                double progress = secondsLeft / totalSeconds;
                bossBar.setProgress(Math.max(0.0, Math.min(1.0, progress)));
            }
        }
        return true;
    }

    /**
     * Remaining seconds; volatile because the task runs on the server's
     * global/main thread while PlaceholderAPI may read it from another thread.
     */
    public int getSecondsLeft() {
        return secondsLeft;
    }
}
