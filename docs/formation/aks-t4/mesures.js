window.MESURES_T4 = {
  "start": "2026-12-27T09:13:23Z",
  "stop_requested": "2026-12-27T09:27:20Z",
  "stopped": "2026-12-27T09:29:18Z",
  "shutdown": {
    "power": "Stopped",
    "state": "Succeeded",
    "gpu_instances": 0,
    "cpu_instances": 0
  },
  "cluster": {
    "observed": "2026-12-27T09:26:46+00:00",
    "nodes": [
      {
        "node": "aks-gpu-76018897-vmss000004",
        "ready": "2026-12-27T09:17:02Z",
        "kubelet": "v1.34.13",
        "kernel": "5.15.0-1130-azure",
        "gpu": "1",
        "sku": "Standard_NC4as_T4_v3",
        "product": "Tesla-T4"
      },
      {
        "node": "aks-gpu-76018897-vmss000005",
        "ready": "2026-12-27T09:17:06Z",
        "kubelet": "v1.34.13",
        "kernel": "5.15.0-1130-azure",
        "gpu": "1",
        "sku": "Standard_NC4as_T4_v3",
        "product": "Tesla-T4"
      },
      {
        "node": "aks-system-16534046-vmss000002",
        "ready": "2026-12-27T09:16:34Z",
        "kubelet": "v1.34.13",
        "kernel": "5.15.0-1130-azure",
        "gpu": null,
        "sku": "Standard_D4as_v7",
        "product": null
      }
    ],
    "workloads": [
      {
        "name": "litellm-864f7486c5-dpkjz",
        "ns": "gateway",
        "state": "Running",
        "ready": "2026-12-27T09:18:25Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "postgres-0",
        "ns": "gateway",
        "state": "Running",
        "ready": "2026-12-27T09:17:33Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "gpu-operator-6799dfcd94-dk7mh",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:17:59Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-container-toolkit-daemonset-gfj24",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:22:50Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-container-toolkit-daemonset-wh7zh",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:22:50Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 1,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-cuda-validator-m4wk5",
        "ns": "gpu-operator",
        "state": "Succeeded",
        "ready": null,
        "start": "2026-12-27T09:23:08Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-cuda-validator-rbs5r",
        "ns": "gpu-operator",
        "state": "Succeeded",
        "ready": null,
        "start": "2026-12-27T09:23:16Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-dcgm-4wm6v",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:24:19Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-dcgm-7ldzd",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:24:09Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-dcgm-exporter-m8k2w",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:25:11Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 1,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-dcgm-exporter-sqt69",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:25:10Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 1,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-device-plugin-daemonset-9x9gw",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:23:27Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-device-plugin-daemonset-ft957",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:23:32Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-driver-daemonset-828mc",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:22:34Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-driver-daemonset-pl7ql",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:22:43Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-operator-validator-g7rqf",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:24:22Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "nvidia-operator-validator-wzd7t",
        "ns": "gpu-operator",
        "state": "Running",
        "ready": "2026-12-27T09:24:16Z",
        "start": "2026-12-27T09:18:03Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "image-prepull-gnt2r",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:22:44Z",
        "start": "2026-12-27T09:17:02Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "image-prepull-zx5s6",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:22:41Z",
        "start": "2026-12-27T09:17:06Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "inference-gateway-istio-5c54c59bcd-gchgc",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:17:29Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "qwen-7b-awq-kserve-bc9df86bd-65rmb",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:26:38Z",
        "start": "2026-12-27T09:23:28Z",
        "node": "aks-gpu-76018897-vmss000004",
        "restarts": 0,
        "gpu_limit": 1
      },
      {
        "name": "qwen-7b-awq-kserve-bc9df86bd-mh7v7",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:26:45Z",
        "start": "2026-12-27T09:23:35Z",
        "node": "aks-gpu-76018897-vmss000005",
        "restarts": 0,
        "gpu_limit": 1
      },
      {
        "name": "qwen-7b-awq-kserve-router-scheduler-85db7bd68-gtxqd",
        "ns": "inference",
        "state": "Running",
        "ready": "2026-12-27T09:17:39Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      },
      {
        "name": "prometheus-kps-prometheus-0",
        "ns": "monitoring",
        "state": "Running",
        "ready": "2026-12-27T09:17:47Z",
        "start": "2026-12-27T09:16:34Z",
        "node": "aks-system-16534046-vmss000002",
        "restarts": 0,
        "gpu_limit": 0
      }
    ],
    "argo": {
      "total": 21,
      "synced_healthy": 21
    }
  },
  "timing": [
    {
      "name": "image-prepull-gnt2r",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:22:43Z",
        "Ready": "2026-12-27T09:22:44Z",
        "PodScheduled": "2026-12-27T09:17:02Z",
        "vllm_start": "2026-12-27T09:22:31Z",
        "vllm_end": "2026-12-27T09:22:31Z",
        "pause_start": "2026-12-27T09:22:44Z"
      }
    },
    {
      "name": "image-prepull-zx5s6",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:22:40Z",
        "Ready": "2026-12-27T09:22:41Z",
        "PodScheduled": "2026-12-27T09:17:06Z",
        "vllm_start": "2026-12-27T09:22:37Z",
        "vllm_end": "2026-12-27T09:22:37Z",
        "pause_start": "2026-12-27T09:22:40Z"
      }
    },
    {
      "name": "qwen-7b-awq-kserve-bc9df86bd-65rmb",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:24:15Z",
        "Ready": "2026-12-27T09:26:38Z",
        "PodScheduled": "2026-12-27T09:23:28Z",
        "storage-initializer_start": "2026-12-27T09:23:32Z",
        "storage-initializer_end": "2026-12-27T09:24:15Z",
        "main_start": "2026-12-27T09:24:16Z"
      }
    },
    {
      "name": "qwen-7b-awq-kserve-bc9df86bd-mh7v7",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:24:22Z",
        "Ready": "2026-12-27T09:26:45Z",
        "PodScheduled": "2026-12-27T09:23:35Z",
        "storage-initializer_start": "2026-12-27T09:23:41Z",
        "storage-initializer_end": "2026-12-27T09:24:22Z",
        "main_start": "2026-12-27T09:24:23Z"
      }
    },
    {
      "name": "nvidia-cuda-validator-m4wk5",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:23:10Z",
        "PodScheduled": "2026-12-27T09:23:08Z",
        "cuda-validation_start": "2026-12-27T09:23:09Z",
        "cuda-validation_end": "2026-12-27T09:23:09Z",
        "nvidia-cuda-validator_start": "2026-12-27T09:23:10Z",
        "nvidia-cuda-validator_end": "2026-12-27T09:23:10Z"
      }
    },
    {
      "name": "nvidia-cuda-validator-rbs5r",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:23:18Z",
        "PodScheduled": "2026-12-27T09:23:16Z",
        "cuda-validation_start": "2026-12-27T09:23:17Z",
        "cuda-validation_end": "2026-12-27T09:23:17Z",
        "nvidia-cuda-validator_start": "2026-12-27T09:23:18Z",
        "nvidia-cuda-validator_end": "2026-12-27T09:23:18Z"
      }
    },
    {
      "name": "nvidia-dcgm-exporter-m8k2w",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:23:11Z",
        "Ready": "2026-12-27T09:25:11Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "toolkit-validation_start": "2026-12-27T09:23:10Z",
        "toolkit-validation_end": "2026-12-27T09:23:10Z",
        "nvidia-dcgm-exporter_start": "2026-12-27T09:24:20Z"
      }
    },
    {
      "name": "nvidia-dcgm-exporter-sqt69",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:23:31Z",
        "Ready": "2026-12-27T09:25:10Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "toolkit-validation_start": "2026-12-27T09:23:14Z",
        "toolkit-validation_end": "2026-12-27T09:23:19Z",
        "nvidia-dcgm-exporter_start": "2026-12-27T09:24:19Z"
      }
    },
    {
      "name": "nvidia-device-plugin-daemonset-9x9gw",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:23:24Z",
        "Ready": "2026-12-27T09:23:27Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "toolkit-validation_start": "2026-12-27T09:23:02Z",
        "toolkit-validation_end": "2026-12-27T09:23:12Z",
        "nvidia-device-plugin_start": "2026-12-27T09:23:26Z"
      }
    },
    {
      "name": "nvidia-device-plugin-daemonset-ft957",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:23:31Z",
        "Ready": "2026-12-27T09:23:32Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "toolkit-validation_start": "2026-12-27T09:23:04Z",
        "toolkit-validation_end": "2026-12-27T09:23:19Z",
        "nvidia-device-plugin_start": "2026-12-27T09:23:32Z"
      }
    },
    {
      "name": "nvidia-driver-daemonset-828mc",
      "node": "aks-gpu-76018897-vmss000005",
      "events": {
        "Initialized": "2026-12-27T09:18:31Z",
        "Ready": "2026-12-27T09:22:34Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "k8s-driver-manager_start": "2026-12-27T09:18:08Z",
        "k8s-driver-manager_end": "2026-12-27T09:18:09Z",
        "nvidia-driver-ctr_start": "2026-12-27T09:18:46Z"
      }
    },
    {
      "name": "nvidia-driver-daemonset-pl7ql",
      "node": "aks-gpu-76018897-vmss000004",
      "events": {
        "Initialized": "2026-12-27T09:18:33Z",
        "Ready": "2026-12-27T09:22:43Z",
        "PodScheduled": "2026-12-27T09:18:03Z",
        "k8s-driver-manager_start": "2026-12-27T09:18:11Z",
        "k8s-driver-manager_end": "2026-12-27T09:18:13Z",
        "nvidia-driver-ctr_start": "2026-12-27T09:18:59Z"
      }
    }
  ],
  "direct": [
    {
      "node": "aks-gpu-76018897-vmss000004",
      "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb",
      "begin": "2026-12-27T09:26:51.125+00:00",
      "end": "2026-12-27T09:26:56.339+00:00",
      "before": 0.0,
      "after": 2.0,
      "requests": [
        {
          "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
          "ttft_s": 1.366,
          "total_s": 2.63,
          "tokens": 63,
          "done": true,
          "has_text": true
        },
        {
          "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
          "ttft_s": 0.482,
          "total_s": 1.814,
          "tokens": 63,
          "done": true,
          "has_text": true
        }
      ]
    },
    {
      "node": "aks-gpu-76018897-vmss000005",
      "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7",
      "begin": "2026-12-27T09:26:51.126+00:00",
      "end": "2026-12-27T09:26:56.324+00:00",
      "before": 0.0,
      "after": 2.0,
      "requests": [
        {
          "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
          "ttft_s": 1.369,
          "total_s": 2.648,
          "tokens": 63,
          "done": true,
          "has_text": true
        },
        {
          "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
          "ttft_s": 0.467,
          "total_s": 1.811,
          "tokens": 63,
          "done": true,
          "has_text": true
        }
      ]
    }
  ],
  "gateway": {
    "model": "qwen-7b-awq",
    "ttft_s": 0.935,
    "total_s": 2.391,
    "tokens": 63,
    "done": true,
    "has_text": true
  },
  "dcgm": [
    {
      "node": "aks-gpu-76018897-vmss000004",
      "pods": [
        "qwen-7b-awq-kserve-bc9df86bd-65rmb"
      ],
      "metrics": {
        "double_ecc": 0.0,
        "free_MiB": 2429.0,
        "used_MiB": 13500.0,
        "temp_C": 49.0,
        "util_pct": 0.0,
        "W": 29.49,
        "pcie_rx_Bps": 25989.0,
        "pcie_tx_Bps": 36806.0,
        "sm_ratio": 1e-06
      }
    },
    {
      "node": "aks-gpu-76018897-vmss000005",
      "pods": [
        "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
      ],
      "metrics": {
        "double_ecc": 0.0,
        "free_MiB": 2429.0,
        "used_MiB": 13500.0,
        "temp_C": 48.0,
        "util_pct": 0.0,
        "W": 30.955,
        "pcie_rx_Bps": 25796.0,
        "pcie_tx_Bps": 36513.0,
        "sm_ratio": 0.000107
      }
    }
  ],
  "prom": {
    "observed": "2026-12-27T09:27:17+00:00",
    "nodes": [
      {
        "labels": {},
        "v": 3.0
      }
    ],
    "allocatable": [
      {
        "labels": {
          "node": "aks-gpu-76018897-vmss000004"
        },
        "v": 1.0
      },
      {
        "labels": {
          "node": "aks-gpu-76018897-vmss000005"
        },
        "v": 1.0
      }
    ],
    "requested_limits": [
      {
        "labels": {
          "node": "aks-gpu-76018897-vmss000004",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb"
        },
        "v": 1.0
      },
      {
        "labels": {
          "node": "aks-gpu-76018897-vmss000005",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
        },
        "v": 1.0
      }
    ],
    "dcgm_vram": [
      {
        "labels": {
          "hostname": "aks-gpu-76018897-vmss000005",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
        },
        "v": 13500.0
      },
      {
        "labels": {
          "hostname": "aks-gpu-76018897-vmss000004",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb"
        },
        "v": 13500.0
      }
    ],
    "dcgm_gpu_peak_2m": [
      {
        "labels": {
          "hostname": "aks-gpu-76018897-vmss000005",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
        },
        "v": 100.0
      },
      {
        "labels": {
          "hostname": "aks-gpu-76018897-vmss000004",
          "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb"
        },
        "v": 87.0
      }
    ],
    "xid": [],
    "requests": [
      {
        "labels": {
          "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
        },
        "v": 2.0
      },
      {
        "labels": {
          "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb"
        },
        "v": 3.0
      }
    ]
  },
  "smi": {
    "time": "2026-12-27T09:26:59+00:00",
    "gpus": [
      {
        "node": "aks-gpu-76018897-vmss000005",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "13501",
        "util_pct": "0",
        "temp_C": "49",
        "W": "31.15",
        "uncorrected_ecc_volatile": "[N/A]"
      },
      {
        "node": "aks-gpu-76018897-vmss000004",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "13501",
        "util_pct": "0",
        "temp_C": "50",
        "W": "29.69",
        "uncorrected_ecc_volatile": "[N/A]"
      }
    ]
  },
  "initial": {
    "time": "2026-12-27T09:22:47+00:00",
    "gpus": [
      {
        "node": "aks-gpu-76018897-vmss000005",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "0",
        "util_pct": "0",
        "temp_C": "46",
        "W": "16.35",
        "uncorrected_ecc_volatile": "[N/A]"
      },
      {
        "node": "aks-gpu-76018897-vmss000004",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "0",
        "util_pct": "0",
        "temp_C": "52",
        "W": "28.71",
        "uncorrected_ecc_volatile": "[N/A]"
      }
    ]
  },
  "warmup": {
    "time": "2026-12-27T09:26:27+00:00",
    "gpus": [
      {
        "node": "aks-gpu-76018897-vmss000005",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "13537",
        "util_pct": "0",
        "temp_C": "45",
        "W": "30.66",
        "uncorrected_ecc_volatile": "[N/A]"
      },
      {
        "node": "aks-gpu-76018897-vmss000004",
        "name": "Tesla T4",
        "driver": "580.95.05",
        "total_MiB": "16384",
        "used_MiB": "13385",
        "util_pct": "87",
        "temp_C": "52",
        "W": "69.52",
        "uncorrected_ecc_volatile": "[N/A]"
      }
    ]
  },
  "early_prom": {
    "observed": "2026-12-27T09:19:07+00:00",
    "nodes": [
      {
        "labels": {},
        "v": 3.0
      }
    ],
    "allocatable": [],
    "assigned": [
      {
        "labels": {
          "pod": "qwen-7b-awq-kserve-bc9df86bd-mh7v7"
        },
        "v": 1.0
      },
      {
        "labels": {
          "pod": "qwen-7b-awq-kserve-bc9df86bd-65rmb"
        },
        "v": 1.0
      }
    ],
    "dcgm_vram": [],
    "dcgm_gpu_peak_2m": [],
    "xid": [],
    "requests": []
  },
  "cuda": [
    {
      "node": "aks-gpu-76018897-vmss000004",
      "pod": "nvidia-cuda-validator-m4wk5",
      "log": [
        "[Vector addition of 50000 elements]",
        "Copy input data from the host memory to the CUDA device",
        "CUDA kernel launch with 196 blocks of 256 threads",
        "Copy output data from the CUDA device to the host memory",
        "Test PASSED",
        "Done"
      ]
    },
    {
      "node": "aks-gpu-76018897-vmss000005",
      "pod": "nvidia-cuda-validator-rbs5r",
      "log": [
        "[Vector addition of 50000 elements]",
        "Copy input data from the host memory to the CUDA device",
        "CUDA kernel launch with 196 blocks of 256 threads",
        "Copy output data from the CUDA device to the host memory",
        "Test PASSED",
        "Done"
      ]
    }
  ],
  "exercise": {
    "prompt": "Explique en deux phrases simples le rôle du GPU dans un serveur d’inférence. Réponds en français.",
    "temperature": 0,
    "max_tokens": 96,
    "stream": true,
    "direct_port": 8000,
    "gateway_port": 4000,
    "api": "/v1/chat/completions"
  }
};
