import { exe, Process } from "./api";

export type Node = { key: string; name: string; index: number | null; children: Node[] };

/** Link each process to its parent. A parent that started before the recording becomes a faded stand-in. */
export function buildTree(events: Process[]): Node[] {
  const byGuid = new Map<string, Node>();
  const nodes = events.map((e, index) => {
    const node: Node = { key: `${index}`, name: exe(e.Image), index, children: [] };
    if (e.ProcessGuid) byGuid.set(e.ProcessGuid, node);
    return node;
  });
  const roots: Node[] = [];
  nodes.forEach((node, index) => {
    const event = events[index];
    const id = event.ParentProcessGuid;
    let parent = id ? byGuid.get(id) : undefined;
    if (!parent && id) {
      parent = { key: id, name: exe(event.ParentImage), index: null, children: [] };
      byGuid.set(id, parent);
      roots.push(parent);
    }
    if (parent && parent !== node) parent.children.push(node);
    else roots.push(node);
  });
  return roots;
}

/** Keep only branches that lead to a flagged process. */
export function prune(nodes: Node[], flagged: Set<number>): Node[] {
  return nodes.flatMap((node) => {
    const children = prune(node.children, flagged);
    const keep = children.length > 0 || (node.index !== null && flagged.has(node.index));
    return keep ? [{ ...node, children }] : [];
  });
}
