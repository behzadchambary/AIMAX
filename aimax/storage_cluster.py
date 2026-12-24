"""Deterministic placement primitives for the AIMAX Storage Network.

The controller currently records node heartbeats only. This module is the
placement foundation; it does not claim that objects are replicated yet.
"""
import hashlib

def rendezvous_order(object_key, nodes):
    """Return healthy nodes in deterministic highest-score-first order."""
    ranked=[]
    for node in nodes:
        if getattr(node,"status",None)!="healthy":
            continue
        node_id=str(getattr(node,"node_id",""))
        if not node_id:
            continue
        digest=hashlib.sha256((str(object_key)+"\0"+node_id).encode("utf-8")).digest()
        ranked.append((int.from_bytes(digest[:8],"big"),node))
    ranked.sort(key=lambda item:item[0],reverse=True)
    return [node for _,node in ranked]

def choose_replicas(object_key, nodes, replica_count=2):
    """Choose distinct healthy nodes; return fewer only if fewer are online."""
    count=max(1,min(int(replica_count),5))
    return rendezvous_order(object_key,nodes)[:count]

def node_capacity_snapshot(nodes):
    healthy=[n for n in nodes if getattr(n,"status",None)=="healthy"]
    return {
        "registered_nodes":len(nodes),
        "healthy_nodes":len(healthy),
        "capacity_bytes":sum(max(0,int(getattr(n,"capacity_bytes",0) or 0)) for n in healthy),
        "used_bytes":sum(max(0,int(getattr(n,"used_bytes",0) or 0)) for n in healthy),
        "replication_ready":len(healthy)>=2,
        "data_plane_enabled":False,
    }
