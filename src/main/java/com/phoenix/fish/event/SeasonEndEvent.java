package com.phoenix.fish.event;

import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.jetbrains.annotations.NotNull;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Fired when a PhoenixFish season ends, before the next season starts.
 *
 * <p>The event carries a snapshot of the final leaderboard ordered from the
 * highest score to the lowest, so listeners can inspect final rankings even
 * after {@link com.phoenix.fish.manager.SeasonManager} resets its state. It is
 * fired synchronously on the thread running the season check (the global
 * server thread on Folia, the main thread on Paper/Spigot).</p>
 *
 * @since 1.7.2
 */
public class SeasonEndEvent extends Event {

    private static final HandlerList HANDLERS = new HandlerList();

    private final int seasonNumber;
    private final Map<UUID, Integer> leaderboard;

    /**
     * Creates a new season end event.
     *
     * @param seasonNumber the number of the season that just ended
     * @param leaderboard  the final scores ordered by rank; copied defensively
     */
    public SeasonEndEvent(int seasonNumber, Map<UUID, Integer> leaderboard) {
        this.seasonNumber = seasonNumber;
        this.leaderboard = leaderboard == null
                ? Collections.emptyMap()
                : Collections.unmodifiableMap(new LinkedHashMap<>(leaderboard));
    }

    /**
     * @return the number of the season that just ended.
     */
    public int getSeasonNumber() {
        return seasonNumber;
    }

    /**
     * @return an unmodifiable snapshot of the final leaderboard ordered from
     *         highest to lowest score.
     */
    public Map<UUID, Integer> getLeaderboard() {
        return leaderboard;
    }

    /**
     * Returns the top players in rank order.
     *
     * @param limit maximum number of players to return (negative returns none)
     * @return an unmodifiable list of the top player UUIDs
     */
    public List<UUID> getTopPlayers(int limit) {
        if (limit <= 0) {
            return Collections.emptyList();
        }
        List<UUID> top = new ArrayList<>(Math.min(limit, leaderboard.size()));
        for (UUID uuid : leaderboard.keySet()) {
            if (top.size() >= limit) {
                break;
            }
            top.add(uuid);
        }
        return Collections.unmodifiableList(top);
    }

    /**
     * @return the final score of a player in the ended season, or {@code 0}
     *         if the player did not participate.
     */
    public int getScore(UUID playerId) {
        if (playerId == null) {
            return 0;
        }
        return leaderboard.getOrDefault(playerId, 0);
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
