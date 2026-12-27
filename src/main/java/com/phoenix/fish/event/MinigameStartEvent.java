package com.phoenix.fish.event;

import com.phoenix.fish.model.CustomFish;
import org.bukkit.entity.Player;
import org.bukkit.event.Cancellable;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.jetbrains.annotations.NotNull;

/**
 * Fired when a PhoenixFish fishing minigame is about to start.
 *
 * <p>The event is fired synchronously on the thread that owns the player
 * (the main server thread on Bukkit/Spigot/Paper, or the player's region
 * thread on Folia). Listeners therefore run in the player's region context,
 * but must not assume the global main thread.</p>
 *
 * <p>This event is {@link Cancellable}: cancelling it prevents the minigame
 * from starting and no fish is awarded. A cancelled start does not fire
 * {@link MinigameEndEvent}.</p>
 *
 * @since 1.7.2
 */
public class MinigameStartEvent extends Event implements Cancellable {

    private static final HandlerList HANDLERS = new HandlerList();

    private final Player player;
    private final CustomFish fish;
    private boolean cancelled;

    /**
     * Creates a new minigame start event.
     *
     * @param player the player starting the minigame, never {@code null}
     * @param fish   the fish that will be caught if the minigame succeeds
     */
    public MinigameStartEvent(Player player, CustomFish fish) {
        this.player = player;
        this.fish = fish;
    }

    /**
     * @return the player starting the minigame.
     */
    public Player getPlayer() {
        return player;
    }

    /**
     * @return the fish being fought in the minigame.
     */
    public CustomFish getFish() {
        return fish;
    }

    @Override
    public boolean isCancelled() {
        return cancelled;
    }

    @Override
    public void setCancelled(boolean cancel) {
        this.cancelled = cancel;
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
