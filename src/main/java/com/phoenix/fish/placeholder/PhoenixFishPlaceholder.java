package com.phoenix.fish.placeholder;

import com.phoenix.fish.PhoenixFish;
import com.phoenix.fish.data.FishingData;
import com.phoenix.fish.manager.ContractManager;
import com.phoenix.fish.manager.MarketManager;
import com.phoenix.fish.manager.SeasonManager;
import com.phoenix.fish.manager.TournamentManager;
import me.clip.placeholderapi.expansion.PlaceholderExpansion;
import net.kyori.adventure.text.minimessage.MiniMessage;
import org.bukkit.OfflinePlayer;
import org.bukkit.entity.Player;
import org.jetbrains.annotations.NotNull;

import java.util.List;
import java.util.Locale;

/**
 * PlaceholderAPI expansion for PhoenixFish.
 *
 * <h2>Available Placeholders</h2>
 *
 * <h3>Player Progression</h3>
 * <ul>
 *   <li>{@code %phoenixfish_level%} — current fishing level</li>
 *   <li>{@code %phoenixfish_xp%} — XP in current level (resets on level-up)</li>
 *   <li>{@code %phoenixfish_xp_required%} — XP needed for next level (level × 100)</li>
 *   <li>{@code %phoenixfish_xp_progress_percent%} — progress % to next level (0-100)</li>
 *   <li>{@code %phoenixfish_total_xp%} — lifetime XP (never resets)</li>
 *   <li>{@code %phoenixfish_skillpoints%} — available skill points (unspent)</li>
 * </ul>
 *
 * <h3>Economy</h3>
 * <ul>
 *   <li>{@code %phoenixfish_balance%} — internal balance (2 decimals)</li>
 * </ul>
 *
 * <h3>Crafting</h3>
 * <ul>
 *   <li>{@code %phoenixfish_crafting_level%} — crafting level</li>
 *   <li>{@code %phoenixfish_crafting_xp%} — XP in current crafting level</li>
 * </ul>
 *
 * <h3>Skills (0-5 each)</h3>
 * <ul>
 *   <li>{@code %phoenixfish_skill_fast%} — Fast Catcher level</li>
 *   <li>{@code %phoenixfish_skill_hunter%} — Master Hunter level</li>
 *   <li>{@code %phoenixfish_skill_double%} — Double Catch level</li>
 *   <li>{@code %phoenixfish_skill_bait%} — Lucky Bait level</li>
 * </ul>
 *
 * <h3>Discovery</h3>
 * <ul>
 *   <li>{@code %phoenixfish_discovered_count%} — discovered fish species count</li>
 *   <li>{@code %phoenixfish_total_fish_count%} — total fish in config</li>
 *   <li>{@code %phoenixfish_discovered_percent%} — discovery % (0-100, 1 decimal)</li>
 *   <li>{@code %phoenixfish_collection_percent%} — alias for discovered_percent (catalog completion %)</li>
 *   <li>{@code %phoenixfish_collection_completed%} — discovered species count</li>
 *   <li>{@code %phoenixfish_collection_total%} — total species in catalog</li>
 *   <li>{@code %phoenixfish_collection_remaining%} — species not yet discovered</li>
 * </ul>
 *
 * <h3>Seasons</h3>
 * <ul>
 *   <li>{@code %phoenixfish_season_rank%} — 1-based leaderboard rank (0 if unranked/disabled)</li>
 *   <li>{@code %phoenixfish_season_score%} — current season score</li>
 *   <li>{@code %phoenixfish_season_number%} — season number</li>
 *   <li>{@code %phoenixfish_season_time_left%} — remaining seconds in the season</li>
 *   <li>{@code %phoenixfish_season_time_left_days%} — remaining days (1 decimal)</li>
 * </ul>
 *
 * <h3>Contracts</h3>
 * <ul>
 *   <li>{@code %phoenixfish_active_contract%} — first unclaimed contract with progress, e.g. "Catch 10 Sea Bass (3/10)"</li>
 *   <li>{@code %phoenixfish_active_contract_name%} — first unclaimed contract display name</li>
 *   <li>{@code %phoenixfish_active_contract_progress%} — progress of the first unclaimed contract (e.g. "3/10")</li>
 *   <li>{@code %phoenixfish_contracts_active%} — number of unclaimed contracts</li>
 *   <li>{@code %phoenixfish_contracts_claimable%} — number of completed, unclaimed contracts</li>
 * </ul>
 *
 * <h3>Market</h3>
 * <ul>
 *   <li>{@code %phoenixfish_market_<fish_id>%} — current dynamic price multiplier (2 decimals, 1.00 default)</li>
 *   <li>{@code %phoenixfish_market_multiplier_<fish_id>%} — alias for the above</li>
 *   <li>{@code %phoenixfish_market_percent_<fish_id>%} — multiplier as whole percentage (100 = normal)</li>
 * </ul>
 *
 * <h3>Records (per fish)</h3>
 * <ul>
 *   <li>{@code %phoenixfish_pb_<fish_id>%} — personal best weight for a fish (2 decimals)</li>
 *   <li>{@code %phoenixfish_sr_<fish_id>%} — server record weight for a fish (2 decimals)</li>
 * </ul>
 *
 * <p>Examples:</p>
 * <pre>{@code
 * %phoenixfish_pb_sea_bass%   → "2.45"
 * %phoenixfish_pb_leviathan%  → "0.00" (never caught)
 * %phoenixfish_sr_golden_fish% → "12.50"
 * }</pre>
 *
 * <h3>Mode</h3>
 * <ul>
 *   <li>{@code %phoenixfish_mode%} — "custom" or "vanilla"</li>
 * </ul>
 *
 * <h3>Tournament</h3>
 * <ul>
 *   <li>{@code %phoenixfish_tournament_active%} — "true" or "false"</li>
 *   <li>{@code %phoenixfish_tournament_score%} — player's current score (0 if not active)</li>
 *   <li>{@code %phoenixfish_tournament_leader%} — leader name (empty if no leader)</li>
 *   <li>{@code %phoenixfish_tournament_leader_score%} — leader's score</li>
 *   <li>{@code %phoenixfish_tournament_time_left%} — remaining seconds (0 if not active)</li>
 * </ul>
 *
 * <h2>Behavior Notes</h2>
 * <ul>
 *   <li>If XP system is disabled, progression placeholders return "0".</li>
 *   <li>If player data not yet loaded (just joined, async load in progress),
 *       progression placeholders return "0" — caller should retry shortly.</li>
 *   <li>Unknown placeholder → returns null (PAPI shows the literal placeholder).</li>
 *   <li>Offline player → still works for PB/SR (UUID-based lookup), but
 *       progression placeholders return "0" (data not cached for offline).</li>
 * </ul>
 */
public class PhoenixFishPlaceholder extends PlaceholderExpansion {

    private final PhoenixFish plugin;

    public PhoenixFishPlaceholder(PhoenixFish plugin) {
        this.plugin = plugin;
    }

    @Override
    public @NotNull String getIdentifier() {
        return "phoenixfish";
    }

    @Override
    public @NotNull String getAuthor() {
        // plugin.yml'deki author field'ı. Birden fazla author varsa ilkini al.
        return plugin.getDescription().getAuthors().isEmpty()
                ? "Sudo"
                : plugin.getDescription().getAuthors().get(0);
    }

    @Override
    public @NotNull String getVersion() {
        // L-10 FIX: if Maven resource filtering failed, plugin.yml would literally contain
        // "${project.version}" as a string. Detect and fall back so the PAPI /papi info list
        // doesn't show a broken placeholder literal.
        String v = plugin.getDescription().getVersion();
        if (v == null || v.isEmpty() || v.contains("${")) {
            return "unknown";
        }
        return v;
    }

    @Override
    public boolean canRegister() {
        // Her zaman register olabilir — sadece PAPI'nin kendisi yüklü olmalı
        // (bu kontrol PhoenixFish.onEnable'da yapılıyor).
        return true;
    }

    @Override
    public boolean persist() {
        // Reload'lar sırasında expansion otomatik kayıt kalmasın diye persist=true.
        // PAPI /papi reload yaptığında expansion silinmez.
        return true;
    }

    @Override
    public String onRequest(OfflinePlayer player, @NotNull String params) {
        if (player == null) {
            // H-24 FIX: return empty string instead of null for unknown/edge cases so
            // PAPI consumers (scoreboards, chat plugins) don't show literal %phoenixfish_...% text.
            return "";
        }

        String lower = params.toLowerCase();

        if (lower.startsWith("tournament_")) {
            return handleTournamentPlaceholder(player, lower);
        }
        if (lower.startsWith("season_")) {
            return handleSeasonPlaceholder(player, lower);
        }
        if (lower.startsWith("contracts_") || lower.startsWith("active_contract")) {
            return handleContractPlaceholder(player, lower);
        }
        if (lower.startsWith("market_")) {
            return handleMarketPlaceholder(lower);
        }

        if (lower.startsWith("pb_")) {
            String fishId = params.substring(3);
            double pb = plugin.getRecordManager().getPersonalRecord(player.getUniqueId(), fishId);
            // L-8 FIX: Locale.US so Turkish locale doesn't produce "2,45" for the placeholder value.
            return String.format(Locale.US, "%.2f", pb);
        }
        if (lower.startsWith("sr_")) {
            String fishId = params.substring(3);
            double sr = plugin.getRecordManager().getServerRecord(fishId);
            return String.format(Locale.US, "%.2f", sr);
        }

        if (lower.equals("mode")) {
            Player online = player.getPlayer();
            if (online != null) {
                return plugin.getFishingModeManager().isVanillaMode(online)
                        ? "vanilla"
                        : "custom";
            }
            return "custom";
        }

        if (plugin.isXpSystemEnabled() && plugin.getCacheManager() != null) {
            FishingData data = plugin.getCacheManager().getData(player.getUniqueId());
            if (data != null) {
                return handleProgressionPlaceholder(data, lower);
            }
        }

        switch (lower) {
            case "level":
            case "xp":
            case "xp_required":
            case "xp_progress_percent":
            case "total_xp":
            case "skillpoints":
            case "crafting_level":
            case "crafting_xp":
            case "skill_fast":
            case "skill_hunter":
            case "skill_double":
            case "skill_bait":
            case "discovered_count":
            case "total_fish_count":
            case "discovered_percent":
            // v1.6.0 — Yeni placeholder'lar
            case "total_catches":
            case "biggest_fish":
            case "biggest_weight":
            case "rarest_fish":
            case "current_streak":
            case "best_streak":
            case "skill_big":
            case "skill_lucky":
            case "skill_stamina":
            case "mutation_count":
            case "total_earnings":
            case "collection_completed":
            case "collection_total":
            case "collection_percent":
            case "collection_remaining":
                return "0";
            default:
                // H-24 FIX: return "" (empty) for unknown placeholder rather than null.
                // PAPI consumers commonly interpret null as "leave the literal text" which leads
                // to ugly %phoenixfish_unknown% showing up in scoreboards and chat.
                return "";
        }
    }

    private String handleProgressionPlaceholder(FishingData data, String lower) {
        switch (lower) {
            case "level":
                return String.valueOf(data.getCurrentLevel());

            case "xp":
                return String.valueOf(data.getCurrentXp());

            case "xp_required":
                return String.valueOf(data.getCurrentLevel() * 100);

            case "xp_progress_percent":
                int required = data.getCurrentLevel() * 100;
                if (required <= 0)
                    return "0";
                double progress = (data.getCurrentXp() * 100.0) / required;
                if (progress > 100.0)
                    progress = 100.0;
                // L-8 FIX: Locale.US so the percent is always formatted with a dot decimal separator.
                return String.format(Locale.US, "%.1f", progress);

            case "total_xp":
                return String.valueOf(data.getTotalXp());

            case "skillpoints":
                return String.valueOf(data.getSkillPoints());

            case "crafting_level":
                return String.valueOf(data.getCraftingLevel());

            case "crafting_xp":
                return String.valueOf(data.getCraftingXp());

            case "skill_fast":
                return String.valueOf(data.getFastCatcher());

            case "skill_hunter":
                return String.valueOf(data.getMasterHunter());

            case "skill_double":
                return String.valueOf(data.getDoubleCatch());

            case "skill_bait":
                return String.valueOf(data.getLuckyBait());

            case "discovered_count":
                return String.valueOf(data.getDiscoveredFish().size());

            case "total_fish_count":
                return String.valueOf(plugin.getFishManager().getFishList().size());

            case "discovered_percent":
                int total = plugin.getFishManager().getFishList().size();
                int discovered = data.getDiscoveredFish().size();
                if (total == 0)
                    return "0";
                return String.format(Locale.US, "%.1f", (discovered * 100.0) / total);

            case "collection_completed":
                return String.valueOf(data.getDiscoveredFish().size());

            case "collection_total":
                return String.valueOf(plugin.getFishManager().getFishList().size());

            case "collection_percent":
                int collectionTotal = plugin.getFishManager().getFishList().size();
                int collectionDone = data.getDiscoveredFish().size();
                if (collectionTotal == 0)
                    return "0";
                return String.format(Locale.US, "%.1f", (collectionDone * 100.0) / collectionTotal);

            case "collection_remaining":
                int remaining = plugin.getFishManager().getFishList().size()
                        - data.getDiscoveredFish().size();
                return String.valueOf(Math.max(0, remaining));

            // v1.6.0 — Yeni placeholder'lar
            case "total_catches":
                return String.valueOf(data.getTotalCatches());

            case "biggest_fish":
                return data.getBiggestFishName() != null ? data.getBiggestFishName() : "—";

            case "biggest_weight":
                return String.format(Locale.US, "%.1f", data.getBiggestWeight());

            case "rarest_fish":
                return data.getRarestCatchName() != null ? data.getRarestCatchName() : "—";

            case "current_streak":
                return String.valueOf(data.getCurrentStreak());

            case "best_streak":
                return String.valueOf(data.getBestStreak());

            case "skill_big":
                return String.valueOf(data.getBigCatch());

            case "skill_lucky":
                return String.valueOf(data.getLuckyCast());

            case "skill_stamina":
                return String.valueOf(data.getStamina());

            case "mutation_count":
                return String.valueOf(data.getMutationCount());

            case "total_earnings":
                return String.format(Locale.US, "%.2f", data.getTotalEarnings());

            default:
                return "";
        }
    }

    private String handleSeasonPlaceholder(OfflinePlayer player, String lower) {
        SeasonManager sm = plugin.getSeasonManager();
        String sub = lower.substring("season_".length());
        if (sm == null || !sm.isEnabled()) {
            return switch (sub) {
                case "rank", "score", "number", "time_left", "time_left_days" -> "0";
                default -> "";
            };
        }
        return switch (sub) {
            case "rank" -> String.valueOf(sm.getRank(player.getUniqueId()));
            case "score" -> String.valueOf(sm.getScore(player.getUniqueId()));
            case "number" -> String.valueOf(sm.getSeasonNumber());
            case "time_left" -> String.valueOf(sm.getTimeRemaining() / 1000L);
            case "time_left_days" -> String.format(Locale.US, "%.1f",
                    sm.getTimeRemaining() / 86_400_000.0);
            default -> "";
        };
    }

    private String handleContractPlaceholder(OfflinePlayer player, String lower) {
        ContractManager cm = plugin.getContractManager();
        boolean textValue = lower.equals("active_contract")
                || lower.equals("active_contract_name")
                || lower.equals("active_contract_progress");
        if (cm == null || !cm.isEnabled()) {
            return textValue ? "" : "0";
        }
        List<ContractManager.Contract> contracts = cm.getContracts(player.getUniqueId());
        switch (lower) {
            case "contracts_active": {
                int active = 0;
                for (ContractManager.Contract c : contracts) {
                    if (!c.claimed()) active++;
                }
                return String.valueOf(active);
            }
            case "contracts_claimable": {
                int claimable = 0;
                for (ContractManager.Contract c : contracts) {
                    if (!c.claimed() && c.isCompleted()) claimable++;
                }
                return String.valueOf(claimable);
            }
            case "active_contract": {
                ContractManager.Contract active = findActiveContract(contracts);
                if (active == null) return "";
                return contractName(active) + " (" + active.amountCaught()
                        + "/" + active.amountNeeded() + ")";
            }
            case "active_contract_name": {
                ContractManager.Contract active = findActiveContract(contracts);
                return active == null ? "" : contractName(active);
            }
            case "active_contract_progress": {
                ContractManager.Contract active = findActiveContract(contracts);
                if (active == null) return "";
                return active.amountCaught() + "/" + active.amountNeeded();
            }
            default:
                return "";
        }
    }

    private static ContractManager.Contract findActiveContract(List<ContractManager.Contract> contracts) {
        if (contracts == null || contracts.isEmpty()) return null;
        for (ContractManager.Contract c : contracts) {
            if (!c.claimed()) return c;
        }
        return null;
    }

    private static String contractName(ContractManager.Contract contract) {
        String name = contract.displayName();
        if (name == null || name.isBlank()) return "Contract";
        String plain = MiniMessage.miniMessage().stripTags(name).trim();
        return plain.isEmpty() ? "Contract" : plain;
    }

    private String handleMarketPlaceholder(String lower) {
        String sub = lower.substring("market_".length());
        boolean percent = false;
        if (sub.startsWith("multiplier_")) {
            sub = sub.substring("multiplier_".length());
        } else if (sub.startsWith("percent_")) {
            percent = true;
            sub = sub.substring("percent_".length());
        }
        if (sub.isEmpty()) return percent ? "100" : "1.00";
        MarketManager mm = plugin.getMarketManager();
        double mult = (mm != null && mm.isEnabled()) ? mm.getMultiplier(sub) : 1.0;
        return percent
                ? String.format(Locale.US, "%.0f", mult * 100.0)
                : String.format(Locale.US, "%.2f", mult);
    }

    private String handleTournamentPlaceholder(OfflinePlayer player, String lower) {
        TournamentManager tm = plugin.getTournamentManager();
        String sub = lower.substring("tournament_".length());

        switch (sub) {
            case "active":
                return String.valueOf(tm.isActive());

            case "score":
                if (!tm.isActive())
                    return "0";
                return String.valueOf(tm.getScore(player.getUniqueId()));

            case "leader":
                if (!tm.isActive())
                    return "";
                return tm.getLeaderName();

            case "leader_score":
                if (!tm.isActive())
                    return "0";
                return String.valueOf(tm.getLeaderScore());

            case "time_left":
                if (!tm.isActive())
                    return "0";
                return String.valueOf(tm.getTimeLeftSeconds());

            default:
                return "";
        }
    }
}
