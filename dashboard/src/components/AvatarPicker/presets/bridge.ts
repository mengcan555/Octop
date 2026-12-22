import {
  CloudSun,
  Cloud,
  Globe2,
  House,
  Laptop2,
  MapPinned,
  MonitorSmartphone,
  Radio,
  SatelliteDish,
  ServerCog,
  WifiHigh,
} from "lucide-react";

import type { AvatarPreset } from "../types";

/** Prefabricated Lucide icons for Bridge connections (``icon_name``). */
export const BRIDGE_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: "cloudy",
    labelKey: "advancedSettings.bridge.iconLabels.cloudy",
    Icon: Cloud,
    tone: "plain",
  },
  {
    id: "cloud",
    labelKey: "advancedSettings.bridge.iconLabels.cloud",
    Icon: CloudSun,
    tone: "plain",
  },
  {
    id: "cloud-cog",
    labelKey: "advancedSettings.bridge.iconLabels.cloud-cog",
    Icon: Cloud,
    tone: "plain",
  },
  {
    id: "globe",
    labelKey: "advancedSettings.bridge.iconLabels.globe",
    Icon: Globe2,
    tone: "plain",
  },
  {
    id: "home",
    labelKey: "advancedSettings.bridge.iconLabels.home",
    Icon: House,
    tone: "plain",
  },
  {
    id: "laptop",
    labelKey: "advancedSettings.bridge.iconLabels.laptop",
    Icon: Laptop2,
    tone: "plain",
  },
  {
    id: "monitor",
    labelKey: "advancedSettings.bridge.iconLabels.monitor",
    Icon: MonitorSmartphone,
    tone: "plain",
  },
  {
    id: "server",
    labelKey: "advancedSettings.bridge.iconLabels.server",
    Icon: ServerCog,
    tone: "plain",
  },
  {
    id: "radio-tower",
    labelKey: "advancedSettings.bridge.iconLabels.radio-tower",
    Icon: Radio,
    tone: "plain",
  },
  {
    id: "wifi",
    labelKey: "advancedSettings.bridge.iconLabels.wifi",
    Icon: WifiHigh,
    tone: "plain",
  },
  {
    id: "satellite",
    labelKey: "advancedSettings.bridge.iconLabels.satellite",
    Icon: SatelliteDish,
    tone: "plain",
  },
  {
    id: "map-pin",
    labelKey: "advancedSettings.bridge.iconLabels.map-pin",
    Icon: MapPinned,
    tone: "plain",
  },
];

export const DEFAULT_BRIDGE_AVATAR_ICON = "cloudy";
