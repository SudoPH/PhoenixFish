package com.phoenix.fish.task;

import com.phoenix.fish.PhoenixFish;
import com.phoenix.fish.manager.ItemFixer;
import com.phoenix.fish.util.SchedulerUtil;
import org.bukkit.Chunk;
import org.bukkit.World;
import org.bukkit.block.BlockState;
import org.bukkit.block.Container;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Scans loaded chunks and fixes PhoenixFish items inside containers.
 *
 * <p>Paper/Purpur: batches 5 chunks per tick on the main thread via
 * {@link SchedulerUtil#runGlobalTimer}. Folia: each chunk is processed on its
 * own region thread through {@link SchedulerUtil#runAtChunk}; container block
 * states are never touched from the wrong region.</p>
 */
public class ContainerFixTask {

    private static final int CHUNKS_PER_TICK = 5;
    private final PhoenixFish plugin;
    private final ItemFixer fixer;
    private final CommandSender notifyTo;
    private final Deque<Chunk> chunkQueue = new ArrayDeque<>();
    private final int totalChunks;
    private final AtomicInteger totalsContainers = new AtomicInteger();
    private final AtomicInteger totalsRods = new AtomicInteger();
    private final AtomicInteger totalsBaits = new AtomicInteger();
    private final AtomicInteger totalsFish = new AtomicInteger();
    private SchedulerUtil.TaskHandle task;
    private final AtomicInteger remainingChunks = new AtomicInteger();
    private volatile boolean finished = false;

    public ContainerFixTask(PhoenixFish plugin, ItemFixer fixer, CommandSender notifyTo) {
        this.plugin = plugin;
        this.fixer = fixer;
        this.notifyTo = notifyTo;

        for (World world : plugin.getServer().getWorlds()) {
            chunkQueue.addAll(Arrays.asList(world.getLoadedChunks()));
        }
        this.totalChunks = chunkQueue.size();
    }

    public int getTotalChunks() {
        return totalChunks;
    }

    /** Start processing (must be called on the global/main thread). */
    public void start() {
        if (chunkQueue.isEmpty()) {
            sendCompletionMessage();
            return;
        }
        if (SchedulerUtil.isFolia()) {
            List<Chunk> chunks = new ArrayList<>(chunkQueue);
            chunkQueue.clear();
            remainingChunks.set(chunks.size());
            for (Chunk chunk : chunks) {
                if (chunk == null || !chunk.isLoaded()) {
                    if (remainingChunks.decrementAndGet() == 0) sendCompletionMessage();
                    continue;
                }
                final World world = chunk.getWorld();
                final int cx = chunk.getX();
                final int cz = chunk.getZ();
                SchedulerUtil.runAtChunk(plugin, world, cx, cz, () -> {
                    try {
                        Chunk current = world.getChunkAt(cx, cz);
                        if (current != null && current.isLoaded()) processChunk(current);
                    } catch (Throwable t) {
                        plugin.getLogger().warning("fixall: failed to scan chunk " + cx + "," + cz
                                + ": " + t.getMessage());
                    } finally {
                        if (remainingChunks.decrementAndGet() == 0) sendCompletionMessage();
                    }
                });
            }
            return;
        }
        task = SchedulerUtil.runGlobalTimer(plugin, this::tickBatch, 0L, 1L);
    }

    private void tickBatch() {
        if (chunkQueue.isEmpty()) {
            if (task != null) task.cancel();
            sendCompletionMessage();
            return;
        }

        int processed = 0;
        while (processed < CHUNKS_PER_TICK && !chunkQueue.isEmpty()) {
            Chunk chunk = chunkQueue.poll();
            processed++;
            if (chunk == null || !chunk.isLoaded()) continue;
            processChunk(chunk);
        }
    }

    private void processChunk(Chunk chunk) {
        for (BlockState state : chunk.getTileEntities(false)) {
            if (!(state instanceof Container container)) continue;
            totalsContainers.incrementAndGet();
            int[] result = fixer.fixInventory(container.getInventory());
            if (result != null && result.length >= 3) {
                totalsRods.addAndGet(result[0]);
                totalsBaits.addAndGet(result[1]);
                totalsFish.addAndGet(result[2]);
            }
        }
    }

    private void sendCompletionMessage() {
        if (finished) return;
        finished = true;
        if (notifyTo == null) return;

        Map<String, String> placeholders = Map.of(
                "%containers%", String.valueOf(totalsContainers.get()),
                "%rods%", String.valueOf(totalsRods.get()),
                "%baits%", String.valueOf(totalsBaits.get()),
                "%fish%", String.valueOf(totalsFish.get()));

        Runnable send = () -> notifyTo.sendMessage(plugin.getMessageManager()
                .getMessage("fixall_done_containers", true, placeholders));
        if (notifyTo instanceof Player player) {
            SchedulerUtil.runPlayer(plugin, player, send);
        } else {
            send.run();
        }
    }
}
