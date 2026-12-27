package com.phoenix.fish.event;

import com.phoenix.fish.model.CustomFish;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.jetbrains.annotations.NotNull;

/**
 * Fired when a PhoenixFish fishing minigame ends, regardless of whether the
 * player won or lost.
 *
 * <p>The event is fired exactly once per started minigame and only after the
 * minigame task has been stopped and removed from the active minigame map.
 * It is fired synchronously on the thread that owns the player (the main
 * server thread on Paper/Spigot, or the player's region thread on Folia).
 * Listeners must not assume the global main thread and should schedule any
 * cross-region work through the appropriate Bukkit/Paper scheduler.</p>
 *
 * <p>Use {@link #isSuccess()} to check the outcome and {@link #getReason()}
 * for the detailed cause. On a successful minigame {@link #getFish()} is the
 * caught fish; on a failed or cancelled minigame it is the fish that was
 * being fought.</p>
 *
 * @since 1.7.2
 */
public class MinigameEndEvent extends Event {

    private static final HandlerList HANDLERS = new HandlerList();

    /**
     * Reason why a minigame ended.
     *
     * @since 1.7.2
     */
    public enum Reason {
        /** The player filled the progress bar and caught the fish. */
        COMPLETED,
        /** The line tension reached its maximum and the fish escaped. */
        TENSION_FAILED,
        /** The minigame was cancelled externally (mode change, quit, shutdown, ...). */
        CANCELLED,
        /** The player went offline or died while the minigame was running. */
        PLAYER_UNAVAILABLE,
        /** The player completed the bar but the catch was aborted (e.g. switched to vanilla mode). */
        ABORTED,
        /** The minigame stopped because of an unexpected internal error. */
        ERROR
    }

    private final Player player;
    private final CustomFish fish;
    private final boolean success;
    private final Reason reason;
    private final double progress;
    private final double tension;

    /**
     * Creates a new minigame end event.
     *
     * @param player   the player whose minigame ended
     * @param fish     the fish that was being caught
     * @param success  {@code true} if the player caught the fish
     * @param reason   the detailed end reason
     * @param progress the progress percentage at the end (0-100)
     * @param tension  the tension percentage at the end (0-100)
     */
    public MinigameEndEvent(Player player, CustomFish fish, boolean success,
                            Reason reason, double progress, double tension) {
        this.player = player;
        this.fish = fish;
        this.success = success;
        this.reason = reason;
        this.progress = progress;
        this.tension = tension;
    }

    /**
     * @return the player whose minigame ended.
     */
    public Player getPlayer() {
        return player;
    }

    /**
     * @return the fish that was being caught (the caught fish when
     *         {@link #isSuccess()} is {@code true}).
     */
    public CustomFish getFish() {
        return fish;
    }

    /**
     * @return {@code true} if the player won the minigame and caught the fish.
     */
    public boolean isSuccess() {
        return success;
    }

    /**
     * @return the detailed reason why the minigame ended.
     */
    public Reason getReason() {
        return reason;
    }

    /**
     * @return the progress percentage at the end of the minigame (0-100).
     */
    public double getProgress() {
        return progress;
    }

    /**
     * @return the line tension percentage at the end of the minigame (0-100).
     */
    public double getTension() {
        return tension;
    }

    @NotNull
    @Override
    public HandlerList getHandlers() {
        return HANDLERS;
    }

    @NotNull
    public static HandlerList getHandlerList() {
        return HANDLERS;
    }
}
