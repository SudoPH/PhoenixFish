package com.phoenix.fish.util;

import io.papermc.paper.threadedregions.scheduler.ScheduledTask;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitTask;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;

/**
 * Paper / Purpur / Folia compatible scheduler facade.
 *
 * <p>On regular Paper/Purpur every helper delegates to {@link Bukkit#getScheduler()}.
 * On Folia it uses the regionised schedulers:</p>
 * <ul>
 *   <li>{@link #runGlobal} / {@link #runGlobalTimer} → {@code GlobalRegionScheduler}</li>
 *   <li>{@link #runAsync} / {@link #runAsyncTimer} → {@code AsyncScheduler}</li>
 *   <li>{@link #runPlayer} / {@link #runPlayerTimer} → {@code EntityScheduler} of the player</li>
 *   <li>{@link #runAtLocation} → {@code RegionScheduler}</li>
 * </ul>
 *
 * <p>All repeating tasks created through this class are tracked per plugin so
 * {@link #cancelAll(Plugin)} cleanly stops them on disable/reload for both
 * platforms (Folia has no equivalent of {@code BukkitScheduler#cancelTasks}).</p>
 *
 * @since 1.7.2
 */
public final class SchedulerUtil {

    private static final boolean FOLIA = detectFolia();
    private static final Map<Plugin, Set<TaskHandle>> TRACKED =
            Collections.synchronizedMap(new WeakHashMap<>());

    private SchedulerUtil() {}

    private static boolean detectFolia() {
        try {
            Class.forName("io.papermc.paper.threadedregions.RegionizedServer");
            return true;
        } catch (Throwable ignored) {
            return false;
        }
    }

    /** True when running on Folia (regionised threaded regions). */
    public static boolean isFolia() {
        return FOLIA;
    }

    /** Cancel handle returned by repeating-task helpers. */
    public interface TaskHandle {
        void cancel();
        boolean isCancelled();
    }

    private static final class Handle implements TaskHandle {
        private final Plugin plugin;
        private final Runnable cancelAction;
        private final java.util.function.BooleanSupplier cancelledSupplier;
        private volatile boolean cancelled;

        Handle(Plugin plugin, Runnable cancelAction, java.util.function.BooleanSupplier cancelledSupplier) {
            this.plugin = plugin;
            this.cancelAction = cancelAction;
            this.cancelledSupplier = cancelledSupplier;
        }

        @Override
        public void cancel() {
            if (cancelled) return;
            cancelled = true;
            try {
                cancelAction.run();
            } catch (Throwable ignored) {
            }
            unregister(plugin, this);
        }

        @Override
        public boolean isCancelled() {
            if (cancelled) return true;
            try {
                return cancelledSupplier != null && cancelledSupplier.getAsBoolean();
            } catch (Throwable t) {
                return true;
            }
        }
    }

    private static TaskHandle track(Plugin plugin, TaskHandle handle) {
        if (plugin == null) return handle;
        synchronized (TRACKED) {
            TRACKED.computeIfAbsent(plugin, k -> ConcurrentHashMap.newKeySet()).add(handle);
        }
        return handle;
    }

    private static void unregister(Plugin plugin, TaskHandle handle) {
        if (plugin == null) return;
        synchronized (TRACKED) {
            Set<TaskHandle> set = TRACKED.get(plugin);
            if (set != null) set.remove(handle);
        }
    }

    /** True when the current thread may safely touch this player/entity. */
    public static boolean isEntityThread(Player player) {
        if (player == null) return false;
        if (!FOLIA) return Bukkit.isPrimaryThread();
        try {
            return Bukkit.isOwnedByCurrentRegion(player);
        } catch (Throwable t) {
            return false;
        }
    }

    // =====================================================================
    //  Global region tasks
    // =====================================================================

    public static void runGlobal(Plugin plugin, Runnable task) {
        if (!FOLIA) {
            Bukkit.getScheduler().runTask(plugin, task);
            return;
        }
        Bukkit.getGlobalRegionScheduler().run(plugin, t -> task.run());
    }

    public static void runGlobalDelayed(Plugin plugin, Runnable task, long delayTicks) {
        long delay = Math.max(0L, delayTicks);
        if (!FOLIA) {
            Bukkit.getScheduler().runTaskLater(plugin, task, delay);
            return;
        }
        Bukkit.getGlobalRegionScheduler().runDelayed(plugin, t -> task.run(), Math.max(1L, delay));
    }

    public static TaskHandle runGlobalTimer(Plugin plugin, Runnable task, long delayTicks, long periodTicks) {
        long delay = Math.max(0L, delayTicks);
        long period = Math.max(1L, periodTicks);
        if (!FOLIA) {
            BukkitTask bt = Bukkit.getScheduler().runTaskTimer(plugin, task, delay, period);
            return track(plugin, new Handle(plugin, bt::cancel, bt::isCancelled));
        }
        ScheduledTask st = Bukkit.getGlobalRegionScheduler()
                .runAtFixedRate(plugin, t -> task.run(), Math.max(1L, delay), period);
        return track(plugin, new Handle(plugin, st::cancel, st::isCancelled));
    }

    // =====================================================================
    //  Async tasks
    // =====================================================================

    public static void runAsync(Plugin plugin, Runnable task) {
        if (!FOLIA) {
            Bukkit.getScheduler().runTaskAsynchronously(plugin, task);
            return;
        }
        Bukkit.getAsyncScheduler().runNow(plugin, t -> task.run());
    }

    public static TaskHandle runAsyncTimer(Plugin plugin, Runnable task, long delayTicks, long periodTicks) {
        long delay = Math.max(0L, delayTicks);
        long period = Math.max(1L, periodTicks);
        if (!FOLIA) {
            BukkitTask bt = Bukkit.getScheduler().runTaskTimerAsynchronously(plugin, task, delay, period);
            return track(plugin, new Handle(plugin, bt::cancel, bt::isCancelled));
        }
        ScheduledTask st = Bukkit.getAsyncScheduler().runAtFixedRate(
                plugin, t -> task.run(),
                Math.max(1L, delay * 50L), Math.max(1L, period * 50L), TimeUnit.MILLISECONDS);
        return track(plugin, new Handle(plugin, st::cancel, st::isCancelled));
    }

    // =====================================================================
    //  Player / entity-bound tasks
    // =====================================================================

    public static void runPlayer(Plugin plugin, Player player, Runnable task) {
        runPlayer(plugin, player, task, null);
    }

    /**
     * Run on the player's entity scheduler; if the player retires (quits)
     * before the task executes, {@code onRetired} runs instead (may be null).
     */
    public static void runPlayer(Plugin plugin, Player player, Runnable task, Runnable onRetired) {
        if (player == null) {
            if (onRetired != null) onRetired.run();
            return;
        }
        if (!player.isOnline()) {
            if (onRetired != null) onRetired.run();
            return;
        }
        if (!FOLIA) {
            Bukkit.getScheduler().runTask(plugin, () -> {
                if (player.isOnline()) task.run();
                else if (onRetired != null) onRetired.run();
            });
            return;
        }
        player.getScheduler().run(plugin, t -> task.run(), onRetired);
    }

    public static void runPlayerDelayed(Plugin plugin, Player player, Runnable task, long delayTicks) {
        if (player == null || !player.isOnline()) return;
        long delay = Math.max(1L, delayTicks);
        if (!FOLIA) {
            Bukkit.getScheduler().runTaskLater(plugin, () -> {
                if (player.isOnline()) task.run();
            }, delay);
            return;
        }
        player.getScheduler().runDelayed(plugin, t -> task.run(), null, delay);
    }

    /**
     * Repeating task bound to the player's entity scheduler. Returns null when
     * the player is offline. The task automatically stops if the player leaves.
     */
    public static TaskHandle runPlayerTimer(Plugin plugin, Player player, Runnable task,
                                            long delayTicks, long periodTicks) {
        if (player == null || !player.isOnline()) return null;
        long delay = Math.max(1L, delayTicks);
        long period = Math.max(1L, periodTicks);
        if (!FOLIA) {
            BukkitTask bt = Bukkit.getScheduler().runTaskTimer(plugin, () -> {
                if (player.isOnline()) task.run();
            }, delay, period);
            return track(plugin, new Handle(plugin, bt::cancel, bt::isCancelled));
        }
        ScheduledTask st = player.getScheduler().runAtFixedRate(
                plugin, t -> task.run(), null, delay, period);
        if (st == null) return null;
        return track(plugin, new Handle(plugin, st::cancel, st::isCancelled));
    }

    // =====================================================================
    //  Location / region tasks
    // =====================================================================

    public static void runAtLocation(Plugin plugin, Location location, Runnable task) {
        if (!FOLIA || location == null || location.getWorld() == null) {
            runGlobal(plugin, task);
            return;
        }
        Bukkit.getRegionScheduler().run(plugin, location, t -> task.run());
    }

    /**
     * Run a task on the region owning the given chunk coordinates (Folia:
     * RegionScheduler; Paper: main thread next tick).
     */
    public static void runAtChunk(Plugin plugin, org.bukkit.World world, int chunkX, int chunkZ, Runnable task) {
        if (!FOLIA || world == null) {
            runGlobal(plugin, task);
            return;
        }
        Bukkit.getRegionScheduler().run(plugin, world, chunkX, chunkZ, t -> task.run());
    }

    // =====================================================================
    //  Cleanup
    // =====================================================================

    /** Cancel every repeating task tracked for this plugin (+ native cancelTasks). */
    public static void cancelAll(Plugin plugin) {
        if (plugin == null) return;
        Set<TaskHandle> copy;
        synchronized (TRACKED) {
            Set<TaskHandle> set = TRACKED.remove(plugin);
            copy = set == null ? Set.of() : new ArrayList<>(set).stream().collect(java.util.stream.Collectors.toSet());
        }
        for (TaskHandle h : copy) {
            try {
                h.cancel();
            } catch (Throwable ignored) {
            }
        }
        try {
            if (FOLIA) {
                Bukkit.getGlobalRegionScheduler().cancelTasks(plugin);
                Bukkit.getAsyncScheduler().cancelTasks(plugin);
            } else {
                Bukkit.getScheduler().cancelTasks(plugin);
            }
        } catch (Throwable ignored) {
        }
    }
}
