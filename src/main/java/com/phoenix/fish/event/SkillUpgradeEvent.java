package com.phoenix.fish.event;

import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.HandlerList;
import org.jetbrains.annotations.NotNull;

/**
 * Fired after a player successfully upgrades a skill in the PhoenixFish skill
 * tree by spending a skill point.
 *
 * <p>This is an informational event: the upgrade has already been applied to
 * the player's data when the event is called. It is fired synchronously on
 * the thread that owns the player (main thread or Folia region thread).</p>
 *
 * <p>Skill IDs are the canonical lowercase IDs returned by
 * {@link com.phoenix.fish.manager.SkillManager#getAllSkillIds()}
 * ({@code fast}, {@code hunter}, {@code double}, {@code bait},
 * {@code big}, {@code lucky}, {@code stamina}).</p>
 *
 * @since 1.7.2
 */
public class SkillUpgradeEvent extends Event {

    private static final HandlerList HANDLERS = new HandlerList();

    private final Player player;
    private final String skillId;
    private final int previousLevel;
    private final int newLevel;

    /**
     * Creates a new skill upgrade event.
     *
     * @param player        the player who upgraded the skill
     * @param skillId       the canonical skill ID that was upgraded
     * @param previousLevel the skill level before the upgrade
     * @param newLevel      the skill level after the upgrade
     */
    public SkillUpgradeEvent(Player player, String skillId, int previousLevel, int newLevel) {
        this.player = player;
        this.skillId = skillId;
        this.previousLevel = previousLevel;
        this.newLevel = newLevel;
    }

    /**
     * @return the player who upgraded the skill.
     */
    public Player getPlayer() {
        return player;
    }

    /**
     * @return the canonical skill ID that was upgraded.
     */
    public String getSkillId() {
        return skillId;
    }

    /**
     * @return the skill level before the upgrade.
     */
    public int getPreviousLevel() {
        return previousLevel;
    }

    /**
     * @return the skill level after the upgrade.
     */
    public int getNewLevel() {
        return newLevel;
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
