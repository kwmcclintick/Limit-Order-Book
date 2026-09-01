#ifndef ORDERPIPELINE_HPP
#define ORDERPIPELINE_HPP
#include <string>
#include <unordered_map>
#include <string_view>

class Book;
class LineParser;

class OrderPipeline {
private:
    Book* book;
    using OrderFunction = void(OrderPipeline::*)(LineParser&);
    std::unordered_map<std::string_view, OrderFunction> orderFunctions;
    void processMarketOrder(LineParser& p);
    void processAddLimitOrder(LineParser& p);
    void processCancelLimitOrder(LineParser& p);
    void processModifyLimitOrder(LineParser& p);
    void processAddStopOrder(LineParser& p);
    void processCancelStopOrder(LineParser& p);
    void processModifyStopOrder(LineParser& p);
    void processAddStopLimitOrder(LineParser& p);
    void processCancelStopLimitOrder(LineParser& p);
    void processModifyStopLimitOrder(LineParser& p);
public:
    OrderPipeline(Book* book);
    void processOrdersFromFile(const std::string& filename);
};
#endif
