#include "OrderPipeline.hpp"
#include <iostream>
#include <fstream>
#include <string>
#include <string_view>
#include <charconv>
#include <chrono>
#include "../Limit_Order_Book/Book.hpp"

class LineParser {
public:
    explicit LineParser(std::string_view line)
        : cur_(line.data()), end_(line.data() + line.size()) {}

    std::string_view nextToken() {
        skipSpaces();
        const char* start = cur_;
        while (cur_ != end_ && *cur_ != ' ' && *cur_ != '\t') ++cur_;
        return std::string_view(start, static_cast<size_t>(cur_ - start));
    }

    int nextInt() {
        skipSpaces();
        int value = 0;
        auto res = std::from_chars(cur_, end_, value);
        cur_ = res.ptr;
        return value;
    }

    bool nextBool() {
        return nextInt() != 0;
    }

private:
    void skipSpaces() {
        while (cur_ != end_ && (*cur_ == ' ' || *cur_ == '\t')) ++cur_;
    }

    const char* cur_;
    const char* end_;
};

OrderPipeline::OrderPipeline(Book* book) : book(book) {
    orderFunctions = {
        {"Market", &OrderPipeline::processMarketOrder},
        {"AddLimit", &OrderPipeline::processAddLimitOrder},
        {"AddMarketLimit", &OrderPipeline::processAddLimitOrder},
        {"CancelLimit", &OrderPipeline::processCancelLimitOrder},
        {"ModifyLimit", &OrderPipeline::processModifyLimitOrder},
        {"AddStop", &OrderPipeline::processAddStopOrder},
        {"CancelStop", &OrderPipeline::processCancelStopOrder},
        {"ModifyStop", &OrderPipeline::processModifyStopOrder},
        {"AddStopLimit", &OrderPipeline::processAddStopLimitOrder},
        {"CancelStopLimit", &OrderPipeline::processCancelStopLimitOrder},
        {"ModifyStopLimit", &OrderPipeline::processModifyStopLimitOrder}
    };
}

void OrderPipeline::processOrdersFromFile(const std::string& filename)
{
    std::ifstream file(filename);
    if (!file.is_open()) {
        std::cerr << "Error opening file: " << filename << std::endl;
        return;
    }

    std::ofstream csvFile("order_processing_times.csv", std::ios::trunc);
    if (!csvFile.is_open()) {
        std::cerr << "Error opening CSV file for writing." << std::endl;
        return;
    }

    std::string line;
    while (std::getline(file, line)) {
        LineParser parser(line);
        std::string_view orderTypeSv = parser.nextToken();

        auto it = orderFunctions.find(orderTypeSv);
        if (it != orderFunctions.end()) {

            auto start = std::chrono::steady_clock::now();

            (this->*(it->second))(parser);

            auto end = std::chrono::steady_clock::now();
            auto duration = std::chrono::duration_cast<std::chrono::nanoseconds>(end - start);

            if (orderTypeSv == "AddLimit") {
                csvFile << orderTypeSv << "," << duration.count() << "," << 0 << "," << book->AVLTreeBalanceCount << "\n";
            } else {
                csvFile << orderTypeSv << "," << duration.count() << "," << book->executedOrdersCount << "," << book->AVLTreeBalanceCount << "\n";
            }
        } else {
            std::cerr << "Unknown order type: " << orderTypeSv << std::endl;
        }
    }
    file.close();
    csvFile.close();
}

void OrderPipeline::processMarketOrder(LineParser& p) {
    int orderId = p.nextInt();
    bool buyOrSell = p.nextBool();
    int shares = p.nextInt();
    book->marketOrder(orderId, buyOrSell, shares);
}

void OrderPipeline::processAddLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    bool buyOrSell = p.nextBool();
    int shares = p.nextInt();
    int limitPrice = p.nextInt();
    book->addLimitOrder(orderId, buyOrSell, shares, limitPrice);
}

void OrderPipeline::processCancelLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    book->cancelLimitOrder(orderId);
}

void OrderPipeline::processModifyLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    int newShares = p.nextInt();
    int newLimit = p.nextInt();
    book->modifyLimitOrder(orderId, newShares, newLimit);
}

void OrderPipeline::processAddStopOrder(LineParser& p) {
    int orderId = p.nextInt();
    bool buyOrSell = p.nextBool();
    int shares = p.nextInt();
    int stopPrice = p.nextInt();
    book->addStopOrder(orderId, buyOrSell, shares, stopPrice);
}

void OrderPipeline::processCancelStopOrder(LineParser& p) {
    int orderId = p.nextInt();
    book->cancelStopOrder(orderId);
}

void OrderPipeline::processModifyStopOrder(LineParser& p) {
    int orderId = p.nextInt();
    int newShares = p.nextInt();
    int newStopPrice = p.nextInt();
    book->modifyStopOrder(orderId, newShares, newStopPrice);
}

void OrderPipeline::processAddStopLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    bool buyOrSell = p.nextBool();
    int shares = p.nextInt();
    int limitPrice = p.nextInt();
    int stopPrice = p.nextInt();
    book->addStopLimitOrder(orderId, buyOrSell, shares, limitPrice, stopPrice);
}

void OrderPipeline::processCancelStopLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    book->cancelStopLimitOrder(orderId);
}

void OrderPipeline::processModifyStopLimitOrder(LineParser& p) {
    int orderId = p.nextInt();
    int newShares = p.nextInt();
    int newLimitPrice = p.nextInt();
    int newStopPrice = p.nextInt();
    book->modifyStopLimitOrder(orderId, newShares, newLimitPrice, newStopPrice);
}
