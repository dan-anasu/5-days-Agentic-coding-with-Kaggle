import os
import json
import traceback
from dotenv import load_dotenv

load_dotenv()

os.environ["GOOGLE_CLOUD_PROJECT"] = "dummy-project"

import sys
sys.path.append("/home/kali/.local/share/uv/tools/google-agents-cli/lib/python3.13/site-packages")

import vertexai
from vertexai._genai.types.common import EvaluationDataset
from google.agents.cli.eval.eval_utils import prepare_eval_metrics

def main():
    try:
        config_path = "tests/eval/eval_config.yaml"
        traces_path = "artifacts/traces/generated_traces.json"
        
        metrics, local_custom_count, remote_custom_count = prepare_eval_metrics(
            config_path=config_path,
            metrics_str=None,
        )
        print(f"Loaded {local_custom_count} local metrics.")
        
        with open(traces_path, "r") as f:
            dataset_dict = json.load(f)
            
        dataset = EvaluationDataset.model_validate(dataset_dict)
        print(f"Loaded {len(dataset.eval_cases)} cases.")
        
        print("Initializing VertexAI Client...")
        client = vertexai.Client(project=None, location=None)
        
        print("Running evaluate...")
        result = client.evals.evaluate(dataset=dataset, metrics=metrics)
        print("Evaluate Succeeded!")
        print(result)
        
    except Exception as e:
        print("Evaluate Failed with exception:")
        traceback.print_exc()

if __name__ == "__main__":
    main()
