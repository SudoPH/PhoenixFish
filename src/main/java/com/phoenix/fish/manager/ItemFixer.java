package com.phoenix.fish.manager;

import com.phoenix.fish.PhoenixFish;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.minimessage.MiniMessage;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.FileConfiguration;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.block.DoubleChest;
import org.bukkit.entity.Player;
import org.bukkit.inventory.BlockInventoryHolder;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;

import java.io.File;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class ItemFixer {

    public enum FixResult {
        NONE, ROD, BAIT, FISH, FAILED
    }

    public record ItemIdentifier(Material material, int customModelData) {
    }

    private final PhoenixFish plugin;
    private final MiniMessage miniMessage;
    private final NamespacedKey rodKey;
    private final NamespacedKey baitKey;
    private final NamespacedKey fishMutationKey;

    private final Map<ItemIdentifier, ConfigurationSection> rodCache;
    private final Map<String, ConfigurationSection> rodIdCache;

    public ItemFixer(PhoenixFish plugin) {
        this.plugin = plugin;
        this.miniMessage = MiniMessage.miniMessage();
        this.rodKey = new NamespacedKey(plugin, "luck_multiplier");
        this.baitKey = new NamespacedKey(plugin, "bait_id");
        this.fishMutationKey = new NamespacedKey(plugin, "fish_mutation");
        this.rodCache = new ConcurrentHashMap<>();
        this.rodIdCache = new ConcurrentHashMap<>();

        cacheRodConfigurations();
    }

    private void cacheRodConfigurations() {
        // v1.8.5 — Rod data is always loaded from rods.yml at the data folder root.
        // The localized display-name + lore are looked up per-rod via ContentLanguageManager.
        File rodFile = new File(plugin.getDataFolder(), "rods.yml");
        if (!rodFile.exists()) {
            plugin.saveResource("rods.yml", false);
            rodFile = new File(plugin.getDataFolder(), "rods.yml");
        }

        plugin.getLogger().info("Loading rods from: rods.yml (lang="
                + plugin.getContentLanguageManager().getLanguage() + ")");

        FileConfiguration rodConfig = YamlConfiguration.loadConfiguration(rodFile);
        ConfigurationSection rodsSec = rodConfig.getConfigurationSection("rods");
        if (rodsSec == null)
            return;

        for (String key : rodsSec.getKeys(false)) {
            ConfigurationSection sec = rodsSec.getConfigurationSection(key);
            if (sec == null)
                continue;

            String matStr = sec.getString("material", "FISHING_ROD").toUpperCase();
            Material mat = Material.matchMaterial(matStr);
            if (mat == null)
                continue;

            int cmd = sec.getInt("custom-model-data", 0);

            ItemIdentifier identifier = new ItemIdentifier(mat, cmd);
            if (rodCache.putIfAbsent(identifier, sec) != null) {
                plugin.getLogger().warning("Duplicate rod cache key for rod " + key
                        + " (material=" + mat + ", cmd=" + cmd
                        + ") — conflicts with an earlier rod. Legacy items may resolve wrong.");
            }
            rodIdCache.put(key.toLowerCase(), sec);
        }
    }

    public void reload() {
        rodCache.clear();
        rodIdCache.clear();
        cacheRodConfigurations();
        plugin.getLogger().info("ItemFixer: rods.yml reloaded ("
                + rodIdCache.size() + " rods cached).");
    }

    public int[] fixInventory(Inventory inv) {
        if (inv == null)
            return new int[] { 0, 0, 0 };
        InventoryHolder holder = inv.getHolder();
        // Foreign/custom plugin GUIs must never be rewritten. Only player
        // inventories (incl. ender chests), block containers and double chests
        // are safe targets for automatic item fixes.
        if (holder != null
                && !(holder instanceof Player)
                && !(holder instanceof BlockInventoryHolder)
                && !(holder instanceof DoubleChest)) {
            return new int[] { 0, 0, 0 };
        }
        return fixContents(inv.getContents(), inv);
    }

    /** Returns counts as {rods, baits, fish} updated. */
    public int[] fixContents(ItemStack[] contents, Inventory inv) {
        int rods = 0, baits = 0, fish = 0;
        if (contents == null)
            return new int[] { 0, 0, 0 };

        for (int i = 0; i < contents.length; i++) {
            ItemStack item = contents[i];
            if (item == null || item.getType().isAir())
                continue;

            FixResult result = fixItem(item);
            if (result == FixResult.ROD) {
                rods++;
                if (inv != null)
                    inv.setItem(i, item);
            } else if (result == FixResult.BAIT) {
                baits++;
                if (inv != null)
                    inv.setItem(i, item);
            } else if (result == FixResult.FISH) {
                fish++;
                if (inv != null)
                    inv.setItem(i, item);
            }
        }

        return new int[] { rods, baits, fish };
    }

    public FixResult fixItem(ItemStack itemInHand) {
        if (itemInHand == null || itemInHand.getType().isAir())
            return FixResult.NONE;

        ItemMeta meta = itemInHand.getItemMeta();
        if (meta == null)
            return FixResult.NONE;

        boolean isRod = meta.getPersistentDataContainer().has(rodKey, PersistentDataType.DOUBLE);
        boolean isBait = meta.getPersistentDataContainer().has(baitKey, PersistentDataType.STRING);

        if (isRod)
            return fixRod(itemInHand, meta);
        if (isBait)
            return fixBait(itemInHand, meta);

        // Only auto-adopt rods with a non-zero custom model data. CMD 0 is
        // indistinguishable from vanilla rods and foreign plugin GUI rods
        // (e.g. menu icons made of FISHING_ROD) — those must never be
        // rewritten into our default rod. Real PhoenixFish rods always carry
        // the rodKey PDC (checked above), even default_rod with CMD 0.
        if (itemInHand.getType() == Material.FISHING_ROD && ItemUtils.getCMD(itemInHand) > 0) {
            ConfigurationSection rodSec = findRodByItem(itemInHand);
            if (rodSec != null) {
                double luck = rodSec.getDouble("luck-multiplier", 1.0);
                meta.getPersistentDataContainer().set(rodKey, PersistentDataType.DOUBLE, luck);
                return fixRod(itemInHand, meta);
            }
        }

        // Fish items: refresh localized display name, base lore, mutation prefix
        // and weight line while preserving the persisted weight/mutation data.
        if (plugin.getFishManager() != null) {
            NamespacedKey fishKey = plugin.getFishManager().getFishKey();
            String fishId = meta.getPersistentDataContainer().get(fishKey, PersistentDataType.STRING);
            if (fishId != null) {
                return fixFish(itemInHand, meta, fishId);
            }
        }

        BaitManager.Bait detectedBait = plugin.getBaitManager().getBaitFromItem(itemInHand);
        if (detectedBait != null) {
            meta.getPersistentDataContainer().set(baitKey, PersistentDataType.STRING, detectedBait.id());
            return fixBait(itemInHand, meta);
        }

        return FixResult.NONE;
    }

    public ConfigurationSection findRodByItem(ItemStack item) {
        int itemCmd = ItemUtils.getCMD(item);
        ItemIdentifier identifier = new ItemIdentifier(item.getType(), itemCmd);
        return rodCache.get(identifier);
    }

    /**
     * v1.3.6 — Material + custom-model-data'dan rod'un ConfigurationSection'unu bul.
     * CraftingManager.createItem() tarif ingredient'ları için kullanır — böylece
     * tarif ekranında "FISHING_ROD ×1" yerine "宇宙鱼竿 ×1" (Çince) gibi
     * gerçek özel olta adı görünür.
     *
     * @param material rod'un Material'ı (genelde FISHING_ROD)
     * @param cmd rod'un custom-model-data değeri
     * @return rod'un ConfigurationSection'u, ya da bulunamazsa null
     */
    public ConfigurationSection findRodConfig(Material material, int cmd) {
        if (material == null) return null;
        // v1.4.0 — cmd == 0 demek "özel model yok" demek (vanilla oltalar).
        // Bu durumda herhangi bir cached rod'a yanlışlıkla match etmesin diye null dön.
        // Aksi halde rods.yml'de cmd=0 olan ilk cached rod, vanilla oltalarla yanlış
        // match olur → /pf fix vanilla oltayı bozar (display-name + luck PDC ekler).
        if (cmd == 0) return null;
        ItemIdentifier identifier = new ItemIdentifier(material, cmd);
        return rodCache.get(identifier);
    }

    /**
     * v1.8.5 — Look up the rod ID for a cached rod section so we can
     * query the ContentLanguageManager for the localized name + lore.
     */
    private String findRodId(ConfigurationSection rodSec) {
        if (rodSec == null) return null;
        String name = rodSec.getName();
        if (name != null && rodIdCache.containsKey(name.toLowerCase())) return name;
        for (Map.Entry<String, ConfigurationSection> e : rodIdCache.entrySet()) {
            if (e.getValue() == rodSec) return e.getKey();
        }
        return null;
    }

    /** Markers used by old configs to store duplicated rod stat lore lines. */
    private static final String[] ROD_STAT_MARKERS = {
            "luck multiplier", "şans çarpanı", "幸运倍率",
            "required fishing level", "gereken balıkçılık seviyesi", "gerekli balıkçılık seviyesi", "所需钓鱼等级"
    };

    private static String stripTags(String line) {
        return line == null ? "" : line.replaceAll("<[^>]+>", "").trim();
    }

    private boolean isLegacyRodStatLine(String line) {
        String plain = stripTags(line).toLowerCase(Locale.ROOT);
        for (String marker : ROD_STAT_MARKERS) {
            if (plain.contains(marker)) {
                return true;
            }
        }
        return false;
    }

    /**
     * Drops the legacy hand-written blank + "Luck Multiplier" + "Required
     * Fishing Level" block from configured lore. Those values used to be
     * duplicated in rods.yml and every lang/&lt;code&gt;/rods.yml, so they drifted
     * out of sync with the real luck-multiplier / fishing-level-requirement
     * values. Stats are now generated from the actual config values.
     */
    private List<String> stripLegacyRodStatLines(List<String> lines) {
        List<String> result = new ArrayList<>(lines == null ? List.of() : lines);
        while (!result.isEmpty()) {
            String last = result.get(result.size() - 1);
            if (stripTags(last).isEmpty() || isLegacyRodStatLine(last)) {
                result.remove(result.size() - 1);
            } else {
                break;
            }
        }
        return result;
    }

    private static String formatLuck(double luck) {
        BigDecimal decimal = BigDecimal.valueOf(luck).stripTrailingZeros();
        if (decimal.scale() < 0) {
            decimal = decimal.setScale(0);
        }
        String text = decimal.toPlainString();
        if (!text.contains(".")) {
            text += ".0";
        }
        return text;
    }

    /**
     * Applies the shared rod display name, custom model data and lore.
     * Lore = localized description lines + dynamically generated stat lines
     * (luck multiplier and required fishing level from rods.yml).
     */
    private void applyRodMeta(ItemMeta meta, ConfigurationSection rodSec) {
        String rodId = findRodId(rodSec);
        String defaultRodName = plugin.getMessageManager().getPlainMessage("item_default_rod_name");
        String inlineName = rodSec.getString("display-name", defaultRodName);
        String localizedName = (rodId != null)
                ? plugin.getContentLanguageManager().getRodName(rodId, inlineName)
                : inlineName;
        meta.displayName(ItemUtils.noItalic(miniMessage.deserialize(localizedName)));

        ItemUtils.applyCustomModelData(meta, rodSec);

        // Custom rods shimmer with the enchantment glint; the vanilla default rod stays plain.
        boolean customRod = rodSec.getInt("custom-model-data", 0) > 0;
        meta.setEnchantmentGlintOverride(customRod ? Boolean.TRUE : null);

        List<String> inlineLore = rodSec.getStringList("lore");
        List<String> loreLines = (rodId != null)
                ? plugin.getContentLanguageManager().getRodLore(rodId, inlineLore)
                : inlineLore;
        List<String> descriptionLines = stripLegacyRodStatLines(loreLines);

        double luck = rodSec.getDouble("luck-multiplier", 1.0);
        int requiredLevel = Math.max(1, rodSec.getInt("fishing-level-requirement", 1));

        List<Component> loreComponents = new ArrayList<>(descriptionLines.size() + 3);
        for (String line : descriptionLines) {
            loreComponents.add(ItemUtils.noItalic(miniMessage.deserialize(line)));
        }
        if (!loreComponents.isEmpty()) {
            loreComponents.add(Component.empty());
        }
        loreComponents.add(ItemUtils.noItalic(miniMessage.deserialize(
                plugin.getMessageManager().getPlainMessage("rod_lore_luck",
                        Map.of("%luck%", formatLuck(luck))))));
        loreComponents.add(ItemUtils.noItalic(miniMessage.deserialize(
                plugin.getMessageManager().getPlainMessage("rod_lore_level",
                        Map.of("%level%", String.valueOf(requiredLevel))))));
        meta.lore(loreComponents);
    }

    private FixResult fixRod(ItemStack itemInHand, ItemMeta meta) {
        ConfigurationSection rodSec = findRodByItem(itemInHand);

        if (rodSec == null)
            return FixResult.FAILED;

        applyRodMeta(meta, rodSec);
        itemInHand.setItemMeta(meta);
        return FixResult.ROD;
    }

    /**
     * Rebuilds a caught fish item's display name and lore using the currently
     * loaded language pack. Dynamic lines (mutation prefix, weight) are
     * regenerated from persisted PDC data so language switches/updates fix old
     * fish items via /pf fix, /pf fixall and the automatic join/container scan.
     */
    @SuppressWarnings("deprecation")
    private FixResult fixFish(ItemStack itemInHand, ItemMeta meta, String fishId) {
        if (plugin.getFishManager() == null) {
            return FixResult.FAILED;
        }
        com.phoenix.fish.model.CustomFish fish = plugin.getFishManager().getFishById(fishId);
        if (fish == null || fish.itemStack() == null) {
            return FixResult.FAILED;
        }
        ItemStack fresh = fish.itemStack();
        ItemMeta freshMeta = fresh.getItemMeta();
        if (freshMeta == null) {
            return FixResult.FAILED;
        }

        meta.displayName(freshMeta.displayName());

        List<Component> lore = new ArrayList<>();
        String mutationType = meta.getPersistentDataContainer().get(fishMutationKey, PersistentDataType.STRING);
        if (mutationType != null) {
            String prefix = plugin.getConfig().getString(
                    "features.fish-mutations.mutations." + mutationType + ".lore-prefix",
                    "<gold>✦ MUTATED ✦ ");
            lore.add(ItemUtils.noItalic(miniMessage.deserialize(prefix)));
        }
        List<Component> baseLore = freshMeta.lore();
        if (baseLore != null) {
            lore.addAll(baseLore);
        }

        double weight = plugin.getEconomyManager() != null
                ? plugin.getEconomyManager().getWeight(itemInHand) : 0.0;
        if (weight > 0) {
            String formattedWeight = String.format(Locale.US, "%.2f", weight);
            lore.add(ItemUtils.noItalic(plugin.getMessageManager().getMessage(
                    "fish_lore_weight", false, Map.of("%weight%", formattedWeight))));
        }
        meta.lore(lore);

        int cmd = ItemUtils.getCMD(fresh);
        if (cmd > 0) {
            meta.setCustomModelData(cmd);
        }

        itemInHand.setItemMeta(meta);
        return FixResult.FISH;
    }

    @SuppressWarnings("deprecation")
    private FixResult fixBait(ItemStack itemInHand, ItemMeta meta) {
        String baitId = meta.getPersistentDataContainer().get(baitKey, PersistentDataType.STRING);
        if (baitId == null)
            return FixResult.FAILED;

        BaitManager.Bait bait = plugin.getBaitManager().getBaits().get(baitId);
        if (bait == null)
            return FixResult.FAILED;

        ItemMeta freshMeta = bait.item().getItemMeta();
        if (freshMeta == null)
            return FixResult.FAILED;

        meta.displayName(freshMeta.displayName());
        meta.lore(freshMeta.lore());

        int cmd = ItemUtils.getCMD(bait.item());
        if (cmd > 0) {
            meta.setCustomModelData(cmd);
        }

        itemInHand.setItemMeta(meta);
        return FixResult.BAIT;
    }

    public ConfigurationSection getRodConfig(String rodId) {
        return rodIdCache.get(rodId.toLowerCase());
    }

    public Map<String, ConfigurationSection> getRodConfigs() {
        return rodIdCache;
    }

    public ItemStack createRodItem(ConfigurationSection rodSec) {
        String matStr = rodSec.getString("material", "FISHING_ROD").toUpperCase();
        Material mat = Material.matchMaterial(matStr);
        if (mat == null)
            return null;

        ItemStack rod = new ItemStack(mat);
        ItemMeta meta = rod.getItemMeta();
        if (meta == null)
            return rod;

        applyRodMeta(meta, rodSec);

        double luck = rodSec.getDouble("luck-multiplier", 1.0);
        meta.getPersistentDataContainer().set(rodKey, PersistentDataType.DOUBLE, luck);

        rod.setItemMeta(meta);
        return rod;
    }
}
