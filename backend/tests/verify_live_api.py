import urllib.request
import json

def main():
    base_url = "http://localhost:8000/api/v1"
    
    # 1. Test Papers endpoint
    req = urllib.request.Request(f"{base_url}/papers/")
    with urllib.request.urlopen(req) as resp:
        papers = json.loads(resp.read().decode())
        print(f"Papers retrieved: {len(papers)}")
        if papers:
            paper_id = papers[0]["id"]
            title = papers[0]["title"]
            print(f"First Paper ID: {paper_id} | Title: {title}")

            # 2. Test Citations endpoint
            cit_req = urllib.request.Request(f"{base_url}/papers/{paper_id}/citations")
            with urllib.request.urlopen(cit_req) as cit_resp:
                citations = json.loads(cit_resp.read().decode())
                print(f"Citations for first paper: {len(citations)}")

            # 3. Test Results endpoint
            res_req = urllib.request.Request(f"{base_url}/results/{paper_id}")
            try:
                with urllib.request.urlopen(res_req) as res_resp:
                    result = json.loads(res_resp.read().decode())
                    print(f"Analysis result retrieved for paper: {result.get('title')}")
                    math_vis = result.get("math_visuals", {}).get("visualizations", [])
                    print(f"Visualizations in result: {len(math_vis)}")
            except Exception as e:
                print(f"Results endpoint response: {e}")

if __name__ == "__main__":
    main()
