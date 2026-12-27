package com.phoenix.fish.command;

import com.phoenix.fish.PhoenixFish;
import com.phoenix.fish.data.FishingData;
import com.phoenix.fish.manager.FishingModeManager;
import com.phoenix.fish.manager.ItemFixer;
import com.phoenix.fish.manager.ItemUtils;
import com.phoenix.fish.manager.MessageManager;
import com.phoenix.fish.manager.TournamentManager;
import com.phoenix.fish.task.ContainerFixTask;
import com.phoenix.fish.util.SchedulerUtil;
import com.phoenix.fish.util.SoundUtils;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.NamespacedKey;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.jetbrains.annotations.NotNull;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public class FishCommand implements CommandExecutor {

    private static final int MAX_LEVEL_DELTA = 1000;
    private static final int MAX_LEVEL_CAP = 1_000_000;

    private final PhoenixFish plugin;
    /**
     * v1.5.1 — MiniMessage tag'lerini parse ederek renkli mesaj gönderir.
     * player.sendMessage(String) plain text gönderir — <gold> gibi tag'ler literal görünür.
     * Bu helper, tag'leri deserialize edip Component olarak gönderir → renkler doğru render olur.
     */
    private void sendKey(Player player, String key) {
        sendKey(player, key, null);
    }

    private void sendKey(Player player, String key, Map<String, String> placeholders) {
        player.sendMessage(plugin.getMessageManager().getMessage(key, false, placeholders));
    }

    public FishCommand(PhoenixFish plugin) {
        this.plugin = plugin;
    }

    @Override
    public boolean onCommand(@NotNull CommandSender sender, @NotNull Command command, @NotNull String label,
            @NotNull String[] args) {
        // v1.8.5 — /pf settings is allowed from console too. Handle it before
        // the Player cast below.
        if (args.length >= 1 && "settings".equalsIgnoreCase(args[0])) {
            new SettingsCommandHandler(plugin).handle(sender, args);
            return true;
        }

        // Console-friendly / admin target form: /pf giverod <player> <rod-id>
        // (also used by achievement reward-commands from console).
        if (args.length >= 3 && "giverod".equalsIgnoreCase(args[0])) {
            handleGiveRodTarget(sender, args[1], args[2]);
            return true;
        }

        if (!(sender instanceof Player player)) {
            sender.sendMessage(plugin.getMessageManager().getMessage("player_only", true));
            return true;
        }

        if (args.length == 0) {
            sendHelp(player);
            return true;
        }

        switch (args[0].toLowerCase()) {
            case "fix" -> handleFix(player);
            case "fixall" -> handleFixAll(player);
            case "giverod" -> {
                if (args.length < 2) {
                    player.sendMessage(plugin.getMessageManager().getMessage("usage_giverod", true));
                    return true;
                }
                handleGiveRod(player, args[1]);
            }
            case "givebait" -> {
                if (args.length < 2) {
                    player.sendMessage(plugin.getMessageManager().getMessage("usage_givebait", true));
                    return true;
                }
                handleGiveBait(player, args[1]);
            }
            case "catalog" -> {
                // v1.5.0 (F-3) — /pf catalog search <query> → balık ara
                // /pf catalog (alone) → ana menü
                if (args.length >= 2 && "search".equalsIgnoreCase(args[1])) {
                    handleCatalogSearch(player, args);
                } else {
                    plugin.getCatalogManager().openMainMenu(player);
                }
            }
            case "skills" -> plugin.getSkillManager().openMenu(player);
            case "tournament" -> handleTournament(player, args);
            case "sell" -> handleSell(player, args);
            case "toggle" -> handleToggle(player, args);
            case "addlevel" -> handleAddLevel(player, args, false);
            case "addcraft" -> handleAddLevel(player, args, true);
            case "reload" -> handleReload(player);
            // v1.5.0 (F-7) — Admin debug tools
            case "debug" -> handleDebug(player, args);
            // v1.5.0 (F-4) — Skill re-spec (per-player)
            case "respec" -> handleRespec(player, args);
            // v1.6.0 — Achievement GUI
            case "achievements" -> {
                if (plugin.getAchievementManager() != null
                        && plugin.getAchievementManager().isEnabled()) {
                    plugin.getAchievementManager().openGUI(player);
                } else {
                    sendKey(player, "cmd_achievements_disabled");
                }
            }
            // v1.6.0 — Contracts GUI
            case "contracts" -> {
                if (plugin.getContractManager() != null
                        && plugin.getContractManager().isEnabled()) {
                    plugin.getContractManager().openGUI(player);
                } else {
                    sendKey(player, "cmd_contracts_disabled");
                }
            }
            // v1.6.0 — Season info
            case "season" -> {
                if (plugin.getSeasonManager() != null
                        && plugin.getSeasonManager().isEnabled()) {
                    var sm = plugin.getSeasonManager();
                    sendKey(player, "cmd_season_header",
                            Map.of("%season%", String.valueOf(sm.getSeasonNumber())));
                    long remaining = sm.getTimeRemaining();
                    long days = remaining / (24L * 60L * 60L * 1000L);
                    long hours = (remaining % (24L * 60L * 60L * 1000L)) / (60L * 60L * 1000L);
                    sendKey(player, "cmd_season_time_remaining", Map.of(
                            "%days%", String.valueOf(days),
                            "%hours%", String.valueOf(hours)));
                    sendKey(player, "cmd_season_your_score",
                            Map.of("%score%", String.valueOf(sm.getScore(player.getUniqueId()))));
                    var lb = sm.getLeaderboard();
                    int rank = 1;
                    for (var entry : lb.entrySet()) {
                        if (rank > 5) break;
                        String name = Bukkit.getOfflinePlayer(entry.getKey()).getName();
                        if (name == null) name = "???";
                        sendKey(player, "cmd_season_leaderboard_line", Map.of(
                                "%rank%", String.valueOf(rank),
                                "%player%", name,
                                "%points%", String.valueOf(entry.getValue())));
                        rank++;
                    }
                } else {
                    sendKey(player, "cmd_season_disabled");
                }
            }
            default -> sendHelp(player);
        }
        return true;
    }

    /** Admin debug tools: /pf debug player <name> | rod | self */
    private void handleDebug(Player sender, String[] args) {
        if (!sender.hasPermission("phoenixfish.admin")) {
            sender.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }
        if (args.length < 2) {
            sendKey(sender, "cmd_debug_usage");
            return;
        }
        String sub = args[1].toLowerCase();
        if ("self".equals(sub)) {
            var cache = plugin.getCacheManager();
            if (cache == null) {
                sendKey(sender, "cmd_debug_no_cache");
                return;
            }
            FishingData data = cache.getData(sender.getUniqueId());
            if (data == null) {
                sendKey(sender, "cmd_debug_data_not_loaded_self");
                return;
            }
            sendDebugSummary(sender, sender.getName(), data);
            return;
        }
        if ("player".equals(sub)) {
            if (args.length < 3) {
                sendKey(sender, "cmd_debug_usage_player");
                return;
            }
            Player target = Bukkit.getPlayerExact(args[2]);
            if (target == null) {
                sendKey(sender, "cmd_debug_player_not_found", Map.of("%player%", args[2]));
                return;
            }
            var cache = plugin.getCacheManager();
            if (cache == null) {
                sendKey(sender, "cmd_debug_no_cache");
                return;
            }
            FishingData data = cache.getData(target.getUniqueId());
            if (data == null) {
                sendKey(sender, "cmd_debug_data_not_loaded", Map.of("%player%", target.getName()));
                return;
            }
            sendDebugSummary(sender, target.getName(), data);
            return;
        }
        if ("rod".equals(sub)) {
            ItemStack rod = sender.getInventory().getItemInMainHand();
            if (rod == null || rod.getType().isAir()) {
                sendKey(sender, "cmd_debug_hand_empty");
                return;
            }
            sendKey(sender, "cmd_debug_rod_header");
            sendKey(sender, "cmd_debug_material", Map.of("%material%", String.valueOf(rod.getType())));
            int cmd = ItemUtils.getCMD(rod);
            sendKey(sender, "cmd_debug_cmd", Map.of("%cmd%", String.valueOf(cmd)));
            if (rod.hasItemMeta() && rod.getItemMeta().hasDisplayName()) {
                String displayName = PlainTextComponentSerializer.plainText()
                        .serialize(rod.getItemMeta().displayName());
                sendKey(sender, "cmd_debug_display_name", Map.of("%name%", displayName));
            }
            if (rod.hasItemMeta()) {
                NamespacedKey luckKey = new NamespacedKey(plugin, "luck_multiplier");
                Double luck = rod.getItemMeta().getPersistentDataContainer()
                        .get(luckKey, PersistentDataType.DOUBLE);
                if (luck != null) {
                    sendKey(sender, "cmd_debug_luck_pdc", Map.of("%luck%", String.format("%.2f", luck)));
                } else {
                    sendKey(sender, "cmd_debug_luck_none");
                }
            }
            if (plugin.getFishingListener() != null && plugin.getFishingListener().getItemFixer() != null) {
                ConfigurationSection rodSec = plugin.getFishingListener().getItemFixer()
                        .findRodConfig(rod.getType(), cmd);
                if (rodSec != null) {
                    sendKey(sender, "cmd_debug_rod_matched");
                    sendKey(sender, "cmd_debug_rod_luck", Map.of("%luck%",
                            String.valueOf(rodSec.getDouble("luck-multiplier", 1.0))));
                    sendKey(sender, "cmd_debug_rod_level", Map.of("%level%",
                            String.valueOf(rodSec.getInt("fishing-level-requirement", 1))));
                    sendKey(sender, rodSec.contains("minigame")
                            ? "cmd_debug_rod_minigame_yes" : "cmd_debug_rod_minigame_no");
                } else {
                    sendKey(sender, "cmd_debug_rod_not_matched");
                }
            }
            return;
        }
        sendKey(sender, "cmd_debug_usage");
    }

    private void sendDebugSummary(Player sender, String targetName, FishingData data) {
        sendKey(sender, "cmd_debug_summary_header", Map.of("%player%", targetName));
        int maxSkill = data.getMaxSkillLevel();
        sendKey(sender, "cmd_debug_level", Map.of(
                "%level%", String.valueOf(data.getCurrentLevel()),
                "%xp%", String.valueOf(data.getCurrentXp())));
        sendKey(sender, "cmd_debug_crafting_level", Map.of(
                "%level%", String.valueOf(data.getCraftingLevel()),
                "%xp%", String.valueOf(data.getCraftingXp())));
        sendKey(sender, "cmd_debug_balance", Map.of("%balance%", String.format("%.2f", data.getBalance())));
        sendKey(sender, "cmd_debug_skill_points", Map.of("%points%", String.valueOf(data.getSkillPoints())));
        sendKey(sender, "cmd_debug_skill_fast", Map.of(
                "%level%", String.valueOf(data.getFastCatcher()), "%max%", String.valueOf(maxSkill)));
        sendKey(sender, "cmd_debug_skill_hunter", Map.of(
                "%level%", String.valueOf(data.getMasterHunter()), "%max%", String.valueOf(maxSkill)));
        sendKey(sender, "cmd_debug_skill_double", Map.of(
                "%level%", String.valueOf(data.getDoubleCatch()), "%max%", String.valueOf(maxSkill)));
        sendKey(sender, "cmd_debug_skill_bait", Map.of(
                "%level%", String.valueOf(data.getLuckyBait()), "%max%", String.valueOf(maxSkill)));
        sendKey(sender, "cmd_debug_discovered",
                Map.of("%count%", String.valueOf(data.getDiscoveredFish().size())));
    }

    /** Skill re-spec: /pf respec | /pf respec <player> (admin) */
    private void handleRespec(Player sender, String[] args) {
        Player target = sender;
        if (args.length >= 2) {
            if (!sender.hasPermission("phoenixfish.admin")) {
                sender.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
                return;
            }
            target = Bukkit.getPlayerExact(args[1]);
            if (target == null) {
                sendKey(sender, "cmd_debug_player_not_found", Map.of("%player%", args[1]));
                return;
            }
        }
        var cache = plugin.getCacheManager();
        if (cache == null) {
            sendKey(sender, "cmd_respec_unavailable");
            return;
        }
        FishingData data = cache.getData(target.getUniqueId());
        if (data == null) {
            sendKey(sender, "cmd_debug_data_not_loaded", Map.of("%player%", target.getName()));
            return;
        }
        double respecCost = plugin.getConfig().getDouble("xp-system.respec-cost", 0.0);
        if (respecCost > 0 && !sender.hasPermission("phoenixfish.admin")) {
            double balance = data.getBalance();
            if (balance < respecCost) {
                sendKey(sender, "cmd_respec_cost_too_high", Map.of(
                        "%cost%", String.format("%.2f", respecCost),
                        "%balance%", String.format("%.2f", balance)));
                return;
            }
            data.withdrawBalance(respecCost);
        }
        int refunded = data.respecAllSkills();
        sendKey(sender, "cmd_respec_complete", Map.of(
                "%player%", target.getName(), "%points%", String.valueOf(refunded)));
        if (respecCost > 0) {
            sendKey(sender, "cmd_respec_cost", Map.of("%cost%", String.format("%.2f", respecCost)));
        }
    }

    /** Catalog chat search: /pf catalog search <query> */
    private void handleCatalogSearch(Player player, String[] args) {
        if (args.length < 3) {
            sendKey(player, "cmd_catalog_search_usage");
            return;
        }
        StringBuilder query = new StringBuilder();
        for (int i = 2; i < args.length; i++) {
            if (i > 2) query.append(" ");
            query.append(args[i]);
        }
        String q = query.toString().toLowerCase().trim();
        if (q.length() < 2) {
            sendKey(player, "cmd_catalog_search_too_short");
            return;
        }
        List<com.phoenix.fish.model.CustomFish> matches = new ArrayList<>();
        for (com.phoenix.fish.model.CustomFish fish : plugin.getFishManager().getAllFish()) {
            String fishId = fish.id().toLowerCase();
            String fishName = PlainTextComponentSerializer.plainText()
                    .serialize(fish.name()).toLowerCase();
            if (fishId.contains(q) || fishName.contains(q)) {
                matches.add(fish);
            }
        }
        if (matches.isEmpty()) {
            sendKey(player, "cmd_catalog_search_none", Map.of("%query%", q));
            return;
        }
        sendKey(player, "cmd_catalog_search_header", Map.of(
                "%query%", q, "%count%", String.valueOf(matches.size())));
        for (com.phoenix.fish.model.CustomFish fish : matches) {
            String name = PlainTextComponentSerializer.plainText().serialize(fish.name());
            sendKey(player, "cmd_catalog_search_line", Map.of(
                    "%id%", fish.id(),
                    "%name%", name,
                    "%rarity%", String.valueOf(fish.rarity())));
        }
    }

    private void handleSell(Player player, String[] args) {
        if (args.length < 2) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_sell", true));
            return;
        }

        switch (args[1].toLowerCase()) {
            case "hand" -> plugin.getEconomyManager().sellHand(player);
            case "all" -> plugin.getEconomyManager().sellAll(player);
            case "menu", "gui" -> plugin.getEconomyManager().openSellGUI(player);
            default -> player.sendMessage(plugin.getMessageManager().getMessage("usage_sell", true));
        }
    }

    private void handleTournament(Player player, String[] args) {
        if (!player.hasPermission("phoenixfish.tournament.admin")
                && !player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        if (args.length < 2) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_tournament", true));
            return;
        }

        TournamentManager manager = plugin.getTournamentManager();

        switch (args[1].toLowerCase()) {
            case "start" -> {
                if (!manager.isEnabled()) {
                    player.sendMessage(plugin.getMessageManager().getMessage("tournament_disabled", true));
                    return;
                }
                if (manager.isActive()) {
                    player.sendMessage(plugin.getMessageManager().getMessage("tournament_already_active", true));
                    return;
                }
                int minutes = 30;
                if (args.length >= 3) {
                    try {
                        minutes = Integer.parseInt(args[2]);
                    } catch (NumberFormatException e) {
                        player.sendMessage(plugin.getMessageManager().getMessage("tournament_invalid_duration", true));
                        return;
                    }
                    if (minutes <= 0 || minutes > 1440) {
                        player.sendMessage(plugin.getMessageManager().getMessage("tournament_invalid_duration", true));
                        return;
                    }
                }
                manager.start(minutes);

                Map<String, String> ph = Map.of("%minutes%", String.valueOf(minutes));
                Bukkit.broadcast(plugin.getMessageManager().getMessage("tournament_start", true, ph));
            }
            case "stop" -> {
                if (!manager.isActive()) {
                    player.sendMessage(plugin.getMessageManager().getMessage("tournament_no_active", true));
                    return;
                }
                manager.stop(false);
                Bukkit.broadcast(plugin.getMessageManager().getMessage("tournament_stopped", true));
            }
            case "addreward" -> handleAddReward(player, args);
            default -> player.sendMessage(plugin.getMessageManager().getMessage("usage_tournament", true));
        }
    }

    private void handleAddReward(Player player, String[] args) {
        if (args.length < 3) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_addreward", true));
            return;
        }

        int rank;
        try {
            rank = Integer.parseInt(args[2]);
            if (rank <= 0 || rank > 100) {
                player.sendMessage(plugin.getMessageManager().getMessage("usage_addreward", true));
                return;
            }
        } catch (NumberFormatException e) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_addreward", true));
            return;
        }

        ItemStack itemInHand = player.getInventory().getItemInMainHand();
        if (itemInHand == null || itemInHand.getType().isAir()) {
            player.sendMessage(plugin.getMessageManager().getMessage("addreward_no_item", true));
            return;
        }

        String base64 = ItemUtils.itemToBase64(itemInHand);
        if (base64 == null) {
            player.sendMessage(plugin.getMessageManager().getMessage("addreward_error", true));
            return;
        }

        plugin.getConfig().set("tournament.rewards." + rank + ".item", base64);
        SchedulerUtil.runGlobal(plugin, plugin::saveConfig);

        Map<String, String> ph = Map.of("%rank%", String.valueOf(rank));
        player.sendMessage(plugin.getMessageManager().getMessage("addreward_success", true, ph));
    }

    private void handleFix(Player player) {
        if (!player.hasPermission("phoenixfish.use")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        ItemFixer fixer = plugin.getFishingListener().getItemFixer();
        int[] result = fixer.fixInventory(player.getInventory());

        Map<String, String> fixPh = Map.of(
                "%rods%", String.valueOf(result[0]),
                "%baits%", String.valueOf(result[1]),
                "%fish%", String.valueOf(result[2]));
        player.sendMessage(plugin.getMessageManager().getMessage("fix_inventory", true, fixPh));

        SoundUtils.playFromConfig(plugin, player, "sounds.fix",
                Sound.BLOCK_ANVIL_USE, 0.5f, 1.2f);
    }

    private void handleFixAll(Player player) {
        if (!player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        ItemFixer fixer = plugin.getFishingListener().getItemFixer();

        ContainerFixTask task = new ContainerFixTask(plugin, fixer, player);
        Map<String, String> startPh = Map.of("%chunks%", String.valueOf(task.getTotalChunks()));
        player.sendMessage(plugin.getMessageManager().getMessage("fixall_start", true, startPh));
        player.sendMessage(plugin.getMessageManager().getMessage("fixall_offline_note", true));

        // Folia-safe: every player's inventory/ender chest is fixed on that
        // player's own entity/region scheduler. On Paper this just runs on the
        // main thread. Container scan starts afterwards on the global thread.
        List<Player> players = new ArrayList<>(plugin.getServer().getOnlinePlayers());
        java.util.concurrent.atomic.AtomicInteger remaining =
                new java.util.concurrent.atomic.AtomicInteger(players.size());
        java.util.concurrent.atomic.AtomicInteger totalRods = new java.util.concurrent.atomic.AtomicInteger();
        java.util.concurrent.atomic.AtomicInteger totalBaits = new java.util.concurrent.atomic.AtomicInteger();
        java.util.concurrent.atomic.AtomicInteger totalFish = new java.util.concurrent.atomic.AtomicInteger();
        java.util.concurrent.atomic.AtomicInteger playerCount = new java.util.concurrent.atomic.AtomicInteger();

        Runnable finishOnline = () -> SchedulerUtil.runGlobal(plugin, () -> {
            Map<String, String> onlinePh = Map.of(
                    "%players%", String.valueOf(playerCount.get()),
                    "%rods%", String.valueOf(totalRods.get()),
                    "%baits%", String.valueOf(totalBaits.get()),
                    "%fish%", String.valueOf(totalFish.get()));
            player.sendMessage(plugin.getMessageManager().getMessage("fixall_done_online", true, onlinePh));
            try {
                task.start();
            } catch (Exception ex) {
                plugin.getLogger().severe("fixall: failed to start ContainerFixTask: " + ex.getMessage());
                player.sendMessage(plugin.getMessageManager().getMessage("fixall_container_error", true));
            }
        });

        if (players.isEmpty()) {
            finishOnline.run();
            return;
        }

        for (Player online : players) {
            Runnable finished = () -> {
                if (remaining.decrementAndGet() == 0) finishOnline.run();
            };
            SchedulerUtil.runPlayer(plugin, online, () -> {
                try {
                    if (online.isOnline()) {
                        int[] mainResult = fixer.fixInventory(online.getInventory());
                        int[] enderResult = fixer.fixInventory(online.getEnderChest());
                        totalRods.addAndGet(mainResult[0] + enderResult[0]);
                        totalBaits.addAndGet(mainResult[1] + enderResult[1]);
                        totalFish.addAndGet(mainResult[2] + enderResult[2]);
                        playerCount.incrementAndGet();
                    }
                } catch (Exception ex) {
                    plugin.getLogger().warning("fixall: failed to fix inventory of "
                            + online.getName() + ": " + ex.getMessage());
                } finally {
                    finished.run();
                }
            }, finished);
        }
    }

    private void handleGiveRod(Player player, String rodId) {
        if (!player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }
        giveRodTo(player, rodId);
    }

    /**
     * Console/admin target form: /pf giverod &lt;player&gt; &lt;rod-id&gt;.
     * Lets achievement reward-commands (run from console) hand out real
     * PhoenixFish custom rods instead of vanilla fishing rods.
     */
    private void handleGiveRodTarget(CommandSender sender, String targetName, String rodId) {
        if (!sender.hasPermission("phoenixfish.admin")) {
            sender.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }
        Player target = Bukkit.getPlayerExact(targetName);
        if (target == null || !target.isOnline()) {
            sender.sendMessage(plugin.getMessageManager().getMessage("fishing_mode_player_not_found",
                    true, Map.of("%player%", targetName)));
            return;
        }
        giveRodTo(target, rodId);
    }

    /** Create a real custom rod item (meta + PDC + CMD) and hand it to the target. */
    private boolean giveRodTo(Player target, String rodId) {
        rodId = rodId.toLowerCase(java.util.Locale.ROOT);
        ConfigurationSection rodSec = plugin.getFishingListener().getItemFixer().getRodConfig(rodId);

        if (rodSec == null) {
            target.sendMessage(plugin.getMessageManager().getMessage("rod_not_found", true));
            return false;
        }

        ItemStack rod = plugin.getFishingListener().getItemFixer().createRodItem(rodSec);
        if (rod == null) {
            target.sendMessage(plugin.getMessageManager().getMessage("invalid_material", true));
            return false;
        }

        ItemStack copy = rod.clone();
        Map<Integer, ItemStack> overflow = target.getInventory().addItem(copy);
        if (!overflow.isEmpty()) {
            for (ItemStack leftover : overflow.values()) {
                target.getWorld().dropItemNaturally(target.getLocation(), leftover.clone());
            }
        }

        target.sendMessage(plugin.getMessageManager().getMessage("rod_given", true));
        return true;
    }

    private void handleGiveBait(Player player, String baitId) {
        if (!player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        baitId = baitId.toLowerCase();
        ItemStack bait = plugin.getBaitManager().getBaitItem(baitId);
        if (bait == null) {
            player.sendMessage(plugin.getMessageManager().getMessage("bait_not_found", true));
            return;
        }

        ItemStack copy = bait.clone();
        Map<Integer, ItemStack> overflow = player.getInventory().addItem(copy);
        if (!overflow.isEmpty()) {
            for (ItemStack leftover : overflow.values()) {
                player.getWorld().dropItemNaturally(player.getLocation(), leftover.clone());
            }
        }

        Map<String, String> ph = Map.of("%bait_id%", baitId);
        player.sendMessage(plugin.getMessageManager().getMessage("bait_given", true, ph));
    }

    private void handleAddLevel(Player player, String[] args, boolean isCrafting) {
        if (!player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        if (args.length < 2) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_addlevel", true));
            return;
        }

        if (!plugin.isXpSystemEnabled() || plugin.getCacheManager() == null) {
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_xp_disabled", true));
            return;
        }

        int levelsToAdd;
        try {
            levelsToAdd = Integer.parseInt(args[1]);
        } catch (NumberFormatException e) {
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_invalid_number", true));
            return;
        }

        if (levelsToAdd == 0 || Math.abs(levelsToAdd) > MAX_LEVEL_DELTA) {
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_out_of_range", true));
            return;
        }

        FishingData data = plugin.getCacheManager().getData(player.getUniqueId());
        if (data == null) {
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_data_error", true));
            return;
        }

        if (isCrafting) {
            long projected = (long) data.getCraftingLevel() + levelsToAdd;
            if (projected < 1) projected = 1;
            if (projected > MAX_LEVEL_CAP) projected = MAX_LEVEL_CAP;
            int newLevel = (int) projected;
            data.setCraftingLevel(newLevel);
            // v1.4.0 — /pf addcraft hiçbir zaman crafting skill puanı vermez
            // (fishing skill puanı ayrı sistem). Bu bilinçli bir karar.
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_success_crafting", true,
                    Map.of("%amount%", String.valueOf(levelsToAdd),
                            "%level%", String.valueOf(newLevel))));
        } else {
            long projected = (long) data.getCurrentLevel() + levelsToAdd;
            if (projected < 1) projected = 1;
            if (projected > MAX_LEVEL_CAP) projected = MAX_LEVEL_CAP;
            int newLevel = (int) projected;
            data.setCurrentLevel(newLevel);
            // v1.4.0 — /pf addlevel normal levelUp yolunu bypass ettiği için
            // skillPoints artmıyordu. Şimdi sadece POZİTİF level eklemelerinde
            // skill puanı da veriyoruz. Negatif (level düşürme) puan düşürmez.
            if (levelsToAdd > 0) {
                int currentSkillPoints = data.getSkillPoints();
                data.setSkillPoints(currentSkillPoints + levelsToAdd);
            }
            player.sendMessage(plugin.getMessageManager().getMessage("addlevel_success_fishing", true,
                    Map.of("%amount%", String.valueOf(levelsToAdd),
                            "%level%", String.valueOf(newLevel))));
        }
    }

    private void handleToggle(Player player, String[] args) {
        FishingModeManager modeManager = plugin.getFishingModeManager();

        if (args.length == 1) {
            handleToggleResult(player, player, modeManager.toggle(player), true);
            return;
        }

        String sub = args[1].toLowerCase();
        switch (sub) {
            case "status" -> {
                if (args.length >= 3) {
                    if (!player.hasPermission("phoenixfish.admin")) {
                        player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
                        return;
                    }
                    Player target = Bukkit.getPlayerExact(args[2]);
                    if (target == null) {
                        player.sendMessage(plugin.getMessageManager().getMessage("fishing_mode_player_not_found",
                                true, Map.of("%player%", args[2])));
                        return;
                    }
                    sendToggleStatus(player, target, false);
                } else {
                    sendToggleStatus(player, player, true);
                }
            }
            case "reset" -> {
                if (args.length < 3) {
                    player.sendMessage(plugin.getMessageManager().getMessage("usage_toggle_admin_reset", true));
                    return;
                }
                if (!player.hasPermission("phoenixfish.admin")) {
                    player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
                    return;
                }
                Player target = Bukkit.getPlayerExact(args[2]);
                if (target == null) {
                    player.sendMessage(plugin.getMessageManager().getMessage("fishing_mode_player_not_found",
                            true, Map.of("%player%", args[2])));
                    return;
                }

                modeManager.resetPlayer(target.getUniqueId());

                boolean vanilla = modeManager.isVanillaMode(target);
                String modeName = plugin.getMessageManager()
                        .getPlainMessage(vanilla ? "mode_vanilla" : "mode_custom");

                player.sendMessage(plugin.getMessageManager().getMessage("fishing_mode_reset", true,
                        Map.of("%player%", target.getName(), "%mode%", modeName)));
                sendModeInfo(target, vanilla);

                SoundUtils.playFromConfig(plugin, target, "sounds.mode_toggle",
                        Sound.UI_BUTTON_CLICK, 0.6f, 1.5f);
            }
            default -> {
                if (!player.hasPermission("phoenixfish.admin")) {
                    player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
                    return;
                }
                Player target = Bukkit.getPlayerExact(args[1]);
                if (target == null) {
                    player.sendMessage(plugin.getMessageManager().getMessage("fishing_mode_player_not_found",
                            true, Map.of("%player%", args[1])));
                    return;
                }
                handleToggleResult(player, target, modeManager.toggle(target), false);
            }
        }
    }

    private void handleToggleResult(CommandSender actor, Player target,
            FishingModeManager.ToggleResult result, boolean self) {
        MessageManager messages = plugin.getMessageManager();

        switch (result) {
            case SUCCESS -> notifyModeChange(actor, target, self);
            case NO_PERMISSION ->
                    actor.sendMessage(messages.getMessage("no_permission", true));
            case FEATURE_DISABLED ->
                    actor.sendMessage(messages.getMessage("fishing_mode_disabled", true));
            case COOLDOWN -> {
                long seconds = plugin.getFishingModeManager().getRemainingCooldown(target);
                actor.sendMessage(messages.getMessage("fishing_mode_cooldown", true,
                        Map.of("%seconds%", String.valueOf(seconds))));
            }
        }
    }

    private void sendToggleStatus(Player viewer, Player target, boolean self) {
        MessageManager messages = plugin.getMessageManager();
        FishingModeManager modeManager = plugin.getFishingModeManager();

        boolean vanilla = modeManager.isVanillaMode(target);
        String modeName = messages.getPlainMessage(vanilla ? "mode_vanilla" : "mode_custom");

        boolean hasChoice = modeManager.hasPlayerChoice(target);
        String source = messages.getPlainMessage(
                hasChoice ? "fishing_mode_source_choice" : "fishing_mode_source_default");

        if (self) {
            viewer.sendMessage(messages.getMessage("fishing_mode_status", true,
                    Map.of("%mode%", modeName, "%source%", source)));
        } else {
            viewer.sendMessage(messages.getMessage("fishing_mode_status_other", true,
                    Map.of("%player%", target.getName(), "%mode%", modeName, "%source%", source)));
        }
    }

    private void notifyModeChange(CommandSender actor, Player target, boolean self) {
        MessageManager messages = plugin.getMessageManager();

        boolean vanilla = plugin.getFishingModeManager().isVanillaMode(target);
        String modeName = messages.getPlainMessage(vanilla ? "mode_vanilla" : "mode_custom");

        sendModeInfo(target, vanilla);

        if (!self) {
            actor.sendMessage(messages.getMessage("fishing_mode_changed_other", true,
                    Map.of("%player%", target.getName(), "%mode%", modeName)));
        }

        if (plugin.getConfig().getBoolean("fishing-mode.broadcast-change", false)) {
            Bukkit.broadcast(messages.getMessage("fishing_mode_broadcast", true,
                    Map.of("%player%", target.getName(), "%mode%", modeName)));
        }

        SoundUtils.playFromConfig(plugin, target, "sounds.mode_toggle",
                Sound.UI_BUTTON_CLICK, 0.6f, 1.5f);
    }

    private void sendModeInfo(Player target, boolean vanilla) {
        String infoKey = vanilla ? "fishing_mode_vanilla_enabled" : "fishing_mode_custom_enabled";
        for (Component line : plugin.getMessageManager().getMessageList(infoKey, null)) {
            target.sendMessage(line);
        }
    }

    private void sendHelp(Player player) {
        player.sendMessage(plugin.getMessageManager().getMessage("usage_giverod", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_givebait", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_fix", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_catalog", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_skills", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_sell", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_toggle", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_toggle_status", true));
        player.sendMessage(plugin.getMessageManager().getMessage("usage_tournament", true));
        if (player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("usage_fixall", true));
            player.sendMessage(plugin.getMessageManager().getMessage("usage_toggle_admin", true));
            player.sendMessage(plugin.getMessageManager().getMessage("usage_toggle_admin_reset", true));
            player.sendMessage(plugin.getMessageManager().getMessage("usage_addlevel_help", true));
            player.sendMessage(plugin.getMessageManager().getMessage("usage_addcraft_help", true));
            player.sendMessage(plugin.getMessageManager().getMessage("usage_reload", true));
        }
    }

    private void handleReload(Player player) {
        if (!player.hasPermission("phoenixfish.admin")) {
            player.sendMessage(plugin.getMessageManager().getMessage("no_permission", true));
            return;
        }

        player.sendMessage(plugin.getMessageManager().getMessage("reload_started", true));
        // Config/managers must be reloaded on the main server thread: managers
        // mutate live maps, create ItemStacks and schedule Bukkit tasks.
        try {
            plugin.reloadAll();
            player.sendMessage(plugin.getMessageManager().getMessage("plugin_reloaded", true));
        } catch (Exception ex) {
            plugin.getLogger().severe("Reload failed: " + ex.getMessage());
            player.sendMessage(plugin.getMessageManager().getMessage("reload_failed", true));
        }
    }
}