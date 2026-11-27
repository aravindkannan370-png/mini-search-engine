#ifndef INDEX_H
#define INDEX_H

#define MAX_WORD_LENGTH 100
#define MAX_DOCUMENTS 100
#define MAX_WORDS 1000

typedef struct
{
    char document[100];
    int frequency;

} DocumentInfo;


typedef struct
{
    char word[MAX_WORD_LENGTH];

    DocumentInfo documents[MAX_DOCUMENTS];

    int document_count;

} IndexEntry;


void build_index(
    const char *folder_path
);


int get_index_size(void);


IndexEntry *get_index_entry(
    int index
);


#endif