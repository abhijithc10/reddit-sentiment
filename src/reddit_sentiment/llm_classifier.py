import re
import time
from dotenv import load_dotenv
import os
from typing import Literal
import torch
import psycopg
from pydantic import BaseModel,Field
from transformers import AutoModelForCausalLM,AutoTokenizer,pipeline,BitsAndBytesConfig
from langchain_huggingface import HuggingFacePipeline
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda

load_dotenv()

db_connection_string=os.getenv("DB_CONNECTION_STRING")
batch_size=4
db_batch_size=160
validation_run_size=1000
model_name="Qwen/Qwen3.5-4B"

class output_parser(BaseModel):
    category:Literal[
        "explicit_anti_indian_racism",
        "implicit_stereotype_or_bias",
        "criticism_of_government_or_policy",
        "discussing_or_calling_out_racism",
        "neutral_or_unrelated"
    ]
    confidence:int=Field(ge=1,le=5)

parser=PydanticOutputParser(pydantic_object=output_parser)

with open('system_prompt.md','r') as f:
    system_prompt=f.read()

def load_chain(tokenizer,llm):

    def input_parser(input:dict):
        comment=(input["body"] or "N/A")[:200]
        post_title=(input["post_title"] or "N/A")
        post_body=(input["post_body"] or "N/A")[:800]
        parent_chain=(input["parent_chain"] or "N/A")[-800:]

        message=[
            {"role":"system","content":system_prompt},
            {"role":"user","content": (
                f"Post title: {post_title}\n",
                f"Post Body: {post_body}\n",
                f"Parent_chain: {parent_chain}\n",
                f"Target Comment: {comment}"
            )}
        ]
        return tokenizer.apply_chat_template(
            message,
            tokenizer=False,
            add_generation_prompt=True,
            enable_thinking=False
        )


        
    def output_parser(output_text:str):
        think_removed=re.sub(r"<think>.*?</think>",output_text,flags=re.DOTALL).strip()
        match=re.search(r"{.*}",think_removed,flags=re.DOTALL)
        if not match:
            return None
        try:
            return parser.parse(match.group(0))
        except Exception:
            return None
        
    return RunnableLambda(input_parser)|llm|RunnableLambda(output_parser)



def transformer_load():
    tokenizer=AutoTokenizer.from_pretrained(model_name)
    tokenizer.padding_side="left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id=tokenizer.eos_token_id

    bnb_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.bfloat16)

    model=AutoModelForCausalLM.from_pretrained(model_name,quantization_config=bnb_config,device_map="auto")
    text_pipeline=pipeline("text-generation",model=model,tokenizer=tokenizer,batch_size=batch_size,max_new_tokens=100,do_sample=False,return_full_text=False)
    llm=HuggingFacePipeline(pipeline=text_pipeline,batch_size=batch_size)
    return tokenizer,llm


def main():
    tokenizer,llm=transformer_load()
    chain=load_chain(tokenizer,llm)
    start_time=time.perf_counter()
    total_done=0
    last_id=""
    with psycopg.connect(db_connection_string) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM comments_first_pass WHERE llm_category IS NULL")
            remaining=cur.fetchone()[0]
            remaining_to_fetch=min(remaining,validation_run_size) if validation_run_size is not None else remaining
            while total_done<remaining_to_fetch:
                fetch_size=min(db_batch_size,remaining_to_fetch-total_done)
                cur.execute("SELECT id,body,post_title,post_body,parent_chain FROM comments_first_pass WHERE llm_category is NULL AND id>%s ORDER BY ID LIMIT %s",(last_id,min(db_batch_size,fetch_size)))
                batch_data=cur.fetchall()
                if batch_data==None:
                    break
                last_id=batch_data[-1][0]
                batch_inputs=[
                    {"body":row[1],
                     "post_title":row[2],
                     "post_body":row[3],
                     "parent_chain":row[4]
                     }
                    for row in batch_data
                ]
                with torch.inference_mode():
                    predictions=chain.batch(batch_inputs)
                updates=[(pred.category,pred.confidence,row) for row,pred in zip(batch_data,predictions)]

                if updates:
                    cur.execute("""
                    UPDATE comments_first_pass
                    SET llm_category=%s,llm_confidence=%s
                    WHERE id=%s""",
                    updates,)
                    conn.commit()

                elapsed_time=time.perf_counter()-start_time
                total_done+=len(batch_data)
                rate=(total_done/elapsed_time) if elapsed_time>0 else 0
                eta_min=((remaining_to_fetch-total_done)/rate)/60 if rate>0 else 0
                print(
                    f"Processed {total_done:,}/{remaining_to_fetch:,} "
                    f"({len(updates)}/{len(batch_data)} parsed) | "
                    f"{rate:.2f} comments/sec | ETA: {eta_min:.1f} min"
                )



if __name__=="__main__":
    main()
