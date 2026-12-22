import { Empty } from "antd";
import { publicUrl } from "../utils/publicUrl";

/** Shared Ant Design empty illustration, served from ``dashboard/public``. */
export const OCTOP_EMPTY_STATE_SRC = publicUrl("empty-state.svg");

// Table, Select, and `<Empty image={Empty.PRESENTED_IMAGE_SIMPLE} />` read
// these static nodes. Point both at the shared artwork.
Empty.PRESENTED_IMAGE_DEFAULT = OCTOP_EMPTY_STATE_SRC;
Empty.PRESENTED_IMAGE_SIMPLE = OCTOP_EMPTY_STATE_SRC;
