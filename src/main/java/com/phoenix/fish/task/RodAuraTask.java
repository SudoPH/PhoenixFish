package com.phoenix.fish.task;

import com.phoenix.fish.PhoenixFish;
import com.phoenix.fish.manager.ItemFixer;
import com.phoenix.fish.util.SchedulerUtil;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;

import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Spawns a subtle tier-colored aura around players holding a custom
 * PhoenixFish rod. Enhanced rods get a stronger dust trail plus enchant
 * particles. Everything is driven by the {@code rod-effects} config section
 * and is re-read live, so /pf reload applies changes without a restart.
 *
 * <p>v1.7.2 — Folia support: one entity-scheduler timer per online player
 * (instead of a single global BukkitRunnable iterating all players), so
 * inventory/particle access always happens on the player's own region thread.</p>
 */
public class RodAuraTask implements Listener {

    private static final Pattern HEX_COLOR = Pattern.compile("<#([0-9A-Fa-f]{6})>");
    private static final Pattern TAG_COLOR = Pattern.compile("<([a-zA-Z_]+)>");
    private static final Map<String, Color> NAMED_COLORS = Map.ofEntries(
            Map.entry("white", Color.fromRGB(0xF9FFFE)),
            Map.entry("aqua", Color.fromRGB(0x55FFFF)),
            Map.entry("gold", Color.fromRGB(0xFFAA00)),
            Map.entry("gray", Color.fromRGB(0xAAAAAA)),
            Map.entry("dark_gray", Color.fromRGB(0x555555)),
            Map.entry("red", Color.fromRGB(0xFF5555)),
            Map.entry("yellow", Color.fromRGB(0xFFFF55)),
            Map.entry("light_purple", Color.fromRGB(0xFF55FF)),
            Map.entry("dark_purple", Color.fromRGB(0xAA00AA)),
            Map.entry("blue", Color.fromRGB(0x5555FF)),
            Map.entry("dark_aqua", Color.fromRGB(0x00AAAA)),
            Map.entry("dark_red", Color.fromRGB(0xAA0000)),
            Map.entry("dark_green", Color.fromRGB(0x00AA00)),
            Map.entry("green", Color.fromRGB(0x55FF55)),
            Map.entry("orange", Color.fromRGB(0xFFAA00))
    );

    private final PhoenixFish plugin;
    private final Map<UUID, SchedulerUtil.TaskHandle> tasks = new ConcurrentHashMap<>();
    private final Map<UUID, Integer> tickCounters = new ConcurrentHashMap<>();

    public RodAuraTask(PhoenixFish plugin) {
        this.plugin = plugin;
    }

    /** Start per-player aura timers for every online player. */
    public void start() {
        for (Player player : plugin.getServer().getOnlinePlayers()) {
            startFor(player);
        }
    }

    private void startFor(Player player) {
        if (player == null) return;
        stopFor(player.getUniqueId());
        SchedulerUtil.TaskHandle handle = SchedulerUtil.runPlayerTimer(plugin, player,
                () -> tick(player), 20L, 2L);
        if (handle != null) tasks.put(player.getUniqueId(), handle);
    }

    private void stopFor(UUID uuid) {
        SchedulerUtil.TaskHandle old = tasks.remove(uuid);
        tickCounters.remove(uuid);
        if (old != null) {
            try { old.cancel(); } catch (Throwable ignored) { }
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        startFor(event.getPlayer());
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        stopFor(event.getPlayer().getUniqueId());
    }

    private void tick(Player player) {
        if (player == null || !player.isOnline()) return;
        if (!plugin.getConfig().getBoolean("rod-effects.enabled", true)) return;
        int interval = Math.max(2, plugin.getConfig().getInt("rod-effects.interval-ticks", 8));
        int counter = tickCounters.merge(player.getUniqueId(), 1, Integer::sum);
        if (counter % interval != 0) {
            return;
        }

        ItemFixer fixer = plugin.getFishingListener() != null
                ? plugin.getFishingListener().getItemFixer() : null;
        if (fixer == null) return;

        ItemStack hand = player.getInventory().getItemInMainHand();
        if (hand == null || hand.getType().isAir()) return;
        ConfigurationSection rodSec = fixer.findRodByItem(hand);
        if (rodSec == null || rodSec.getInt("custom-model-data", 0) <= 0) return;

        int baseParticles = Math.max(1, plugin.getConfig().getInt("rod-effects.particles", 3));
        int enhancedMultiplier = Math.max(1, plugin.getConfig().getInt("rod-effects.enhanced-multiplier", 2));

        String rodId = rodSec.getName() == null ? "" : rodSec.getName().toLowerCase(Locale.ROOT);
        boolean enhanced = rodId.startsWith("enhanced_");
        Color color = auraColor(rodSec.getString("display-name", ""));
        int count = baseParticles * (enhanced ? enhancedMultiplier : 1);
        Particle.DustOptions dust = new Particle.DustOptions(color, enhanced ? 1.1f : 0.8f);
        Location center = player.getLocation().add(0, 1.0, 0);
        player.getWorld().spawnParticle(Particle.DUST, center, count, 0.35, 0.45, 0.35, 0.0, dust);
        if (enhanced) {
            player.getWorld().spawnParticle(Particle.ENCHANT, center, 1, 0.4, 0.5, 0.4, 0.8);
        }
    }

    /** Extracts the leading display-name color (hex tag or named MiniMessage color). */
    private static Color auraColor(String displayName) {
        if (displayName != null) {
            Matcher hex = HEX_COLOR.matcher(displayName);
            if (hex.find()) {
                return Color.fromRGB(Integer.parseInt(hex.group(1), 16));
            }
            Matcher tag = TAG_COLOR.matcher(displayName);
            if (tag.find()) {
                Color named = NAMED_COLORS.get(tag.group(1).toLowerCase(Locale.ROOT));
                if (named != null) {
                    return named;
                }
            }
        }
        return Color.fromRGB(0xFFCE4A);
    }

    /** Cancel all per-player aura timers (plugin disable). */
    public void shutdown() {
        for (UUID uuid : tasks.keySet().toArray(new UUID[0])) {
            stopFor(uuid);
        }
        tasks.clear();
        tickCounters.clear();
    }
}
