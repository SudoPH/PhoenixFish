package com.phoenix.fish.event;

import com.phoenix.fish.manager.ContractManager;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.jetbrains.annotations.NotNull;

/**
 * Fired when a player's active daily contract reaches its required progress.
 *
 * <p>The event is fired once per contract when it transitions from incomplete
 * to complete. Rewards are not paid yet at this point; the player still has to
 * claim the completed contract through the contracts GUI. The event is fired
 * synchronously on the thread that processed the catch (the player's region
 * thread on Folia).</p>
 *
 * @since 1.7.2
 */
public class ContractCompleteEvent extends Event {

    private static final HandlerList HANDLERS = new HandlerList();

    private final Player player;
    private final ContractManager.Contract contract;

    /**
     * Creates a new contract completion event.
     *
     * @param player   the player who completed the contract
     * @param contract an immutable snapshot of the completed contract
     */
    public ContractCompleteEvent(Player player, ContractManager.Contract contract) {
        this.player = player;
        this.contract = contract;
    }

    /**
     * @return the player who completed the contract.
     */
    public Player getPlayer() {
        return player;
    }

    /**
     * @return the completed contract snapshot.
     */
    public ContractManager.Contract getContract() {
        return contract;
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
